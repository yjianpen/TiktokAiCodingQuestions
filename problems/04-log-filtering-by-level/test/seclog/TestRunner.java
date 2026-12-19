package seclog;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Minimal test harness (no JUnit, so it runs offline):
 *   ./build.sh test
 * Add a test by writing a static void method and listing it in TESTS.
 */
public final class TestRunner {
    interface Test { void run() throws Exception; }

    private static final Clock FIXED = Clock.fixed(Instant.parse("2026-12-01T10:00:00Z"), ZoneOffset.UTC);

    private static final Map<String, Test> TESTS = new java.util.LinkedHashMap<>();
    static {
        TESTS.put("formatter renders all fields", TestRunner::formatterRendersAllFields);
        TESTS.put("level parse accepts WARNING", TestRunner::levelParseAcceptsWarning);
        TESTS.put("child inherits parent level", TestRunner::childInheritsParentLevel);
        TESTS.put("events below threshold are filtered", TestRunner::eventsBelowThresholdAreFiltered);
        TESTS.put("events reach ancestor appenders", TestRunner::eventsReachAncestorAppenders);
        TESTS.put("non-additive logger stops propagation", TestRunner::nonAdditiveStopsPropagation);
        TESTS.put("levels compare by severity everywhere", TestRunner::levelsCompareBySeverityEverywhere);
        TESTS.put("each appender has its own threshold", TestRunner::eachAppenderHasItsOwnThreshold);
        TESTS.put("--console-level limits only the console", TestRunner::consoleLevelLimitsOnlyTheConsole);
        TESTS.put("filters change while producers log", TestRunner::filtersChangeWhileProducersLog);
        TESTS.put("close delivers everything still queued", TestRunner::closeDeliversEverythingQueued);
        TESTS.put("audit events pass levels, thresholds and filters", TestRunner::auditEventsPassEveryFilter);
        TESTS.put("audit events are counted per source", TestRunner::auditEventsAreCountedPerSource);
        TESTS.put("a full queue drops no audit event", TestRunner::fullQueueDropsNoAuditEvent);
        TESTS.put("the summary prints audit counts per source", TestRunner::summaryPrintsAuditCounts);
    }

    public static void main(String[] args) {
        int failed = 0;
        for (Map.Entry<String, Test> t : TESTS.entrySet()) {
            try {
                t.getValue().run();
                System.out.println("PASS  " + t.getKey());
            } catch (Throwable e) {
                failed++;
                System.out.println("FAIL  " + t.getKey() + ": " + e);
            }
        }
        System.out.println((TESTS.size() - failed) + "/" + TESTS.size() + " passed");
        System.exit(failed == 0 ? 0 : 1);
    }

    // ---- helpers -------------------------------------------------------

    static void check(boolean cond, String msg) {
        if (!cond) throw new AssertionError(msg);
    }

    static void eq(Object want, Object got) {
        if (!java.util.Objects.equals(want, got)) throw new AssertionError("want <" + want + "> got <" + got + ">");
    }

    /** Waits until the async dispatcher has delivered {@code n} events to {@code mem}. */
    static void awaitSize(MemoryAppender mem, int n) throws InterruptedException {
        long deadline = System.currentTimeMillis() + 2000;
        while (mem.size() < n && System.currentTimeMillis() < deadline) {
            Thread.sleep(5);
        }
        eq(n, mem.size());
    }

    // ---- tests -----------------------------------------------------------

    static void formatterRendersAllFields() {
        LogEvent e = LogEvent.builder().seq(7).timestamp(FIXED.instant()).level(Level.WARN)
                .logger("auth.login").source("auth").thread("t1").message("login failed")
                .tag("security").field("user", "alice").build();
        String s = new PatternFormatter("%n %d %l %s [%t] %c: %m %g %f").format(e);
        eq("7 2026-12-01T10:00:00Z WARN   auth [t1] auth.login: login failed [security] user=alice", s);
    }

    static void levelParseAcceptsWarning() {
        eq(Level.WARN, Level.parse("warning"));
        eq(Level.ERROR, Level.parse(" Error "));
    }

    static void childInheritsParentLevel() {
        try (LogManager m = new LogManager(1024, FIXED)) {
            m.configure("root=INFO,auth=DEBUG");
            eq(Level.DEBUG, m.getLogger("auth.login.mfa").effectiveLevel());
            eq(Level.INFO, m.getLogger("waf.rules").effectiveLevel());
        }
    }

    static void eventsBelowThresholdAreFiltered() throws Exception {
        try (LogManager m = new LogManager(1024, FIXED)) {
            m.configure("root=WARN");
            MemoryAppender mem = new MemoryAppender("mem");
            m.root().addAppender(mem);
            Logger l = m.getLogger("edr.process");
            l.info("edr", "process started");
            l.warn("edr", "suspicious parent");
            l.error("edr", "unsigned binary");
            awaitSize(mem, 2);
            eq(1L, m.filteredBySource().get("edr"));
        }
    }

    static void eventsReachAncestorAppenders() throws Exception {
        try (LogManager m = new LogManager(1024, FIXED)) {
            MemoryAppender rootMem = new MemoryAppender("root");
            MemoryAppender wafMem = new MemoryAppender("waf");
            m.root().addAppender(rootMem);
            m.getLogger("waf").addAppender(wafMem);
            m.getLogger("waf.rules").log(Level.WARN, "waf", "blocked", Set.of("security"), Map.of("rule", "R901"));
            awaitSize(rootMem, 1);
            awaitSize(wafMem, 1);
            check(rootMem.snapshot().get(0).hasTag("security"), "tag lost");
            eq("R901", rootMem.snapshot().get(0).fields().get("rule"));
        }
    }

    static void nonAdditiveStopsPropagation() throws Exception {
        try (LogManager m = new LogManager(1024, FIXED)) {
            MemoryAppender rootMem = new MemoryAppender("root");
            MemoryAppender dnsMem = new MemoryAppender("dns");
            m.root().addAppender(rootMem);
            Logger dns = m.getLogger("dns");
            dns.addAppender(dnsMem);
            dns.setAdditive(false);
            m.getLogger("dns.resolver").info("dns", "cache miss");
            awaitSize(dnsMem, 1);
            Thread.sleep(50);
            eq(0, rootMem.size());
        }
    }

    static void levelsCompareBySeverityEverywhere() {
        try (LogManager m = new LogManager(1024, FIXED)) {
            Logger l = m.getLogger("waf.rules");
            for (Level threshold : Level.values()) {
                m.configure("root=" + threshold);
                for (Level lvl : Level.values()) {
                    eq(lvl.severity() >= threshold.severity(), l.isEnabled(lvl));  // e.g. NOTICE < WARN
                }
            }
        }
        // compareTo, and so the summary's "by level" (a TreeMap), follow the declaration order.
        CountingAppender counter = new CountingAppender();
        Level[] all = Level.values();
        for (int i = all.length - 1; i >= 0; i--) {
            counter.append(LogEvent.builder().level(all[i]).source("waf").build());
        }
        List<Level> bySeverity = new ArrayList<>(List.of(all));
        bySeverity.sort(java.util.Comparator.comparingInt(Level::severity));
        eq(bySeverity, new ArrayList<>(counter.byLevel().keySet()));
    }

    static void eachAppenderHasItsOwnThreshold() throws Exception {
        try (LogManager m = new LogManager(1024, FIXED)) {
            MemoryAppender console = new MemoryAppender("console");
            MemoryAppender counter = new MemoryAppender("counter");
            m.root().addAppender(console);
            m.root().addAppender(counter);
            m.setAppenderLevel("console", Level.WARN);
            Logger l = m.getLogger("waf.rules");
            for (Level lvl : List.of(Level.INFO, Level.NOTICE, Level.WARN, Level.ERROR)) {
                l.log(lvl, "waf", "event");
            }
            awaitSize(counter, 4);  // the counter has no threshold of its own: it sees all 4
            List<Level> seen = new ArrayList<>();
            for (LogEvent e : console.snapshot()) {
                seen.add(e.level());
            }
            eq(List.of(Level.WARN, Level.ERROR), seen);

            m.setAppenderLevel("console", null);  // removed: the console sees INFO again
            l.info("waf", "after");
            awaitSize(console, 3);
        }
    }

    static void consoleLevelLimitsOnlyTheConsole() throws Exception {
        ByteArrayOutputStream captured = new ByteArrayOutputStream();
        PrintStream stdout = System.out;
        System.setOut(new PrintStream(captured, true));
        try {
            Main.main(new String[] {"--events", "2000", "--sources", "waf", "--console-level", "warning"});
        } finally {
            System.setOut(stdout);
        }
        int consoleLines = 0;
        for (String line : captured.toString().split("\n")) {
            String[] cols = line.split("\\s+");
            if (cols[0].endsWith("Z") && cols[0].contains("T")) {  // a console line starts with its timestamp
                consoleLines++;
                // waf's NOTICE events are all tagged security: audit records pass any threshold (Problem 4).
                Level lvl = Level.parse(cols[1]);
                check(lvl.isAtLeast(Level.WARN) || lvl == Level.NOTICE, "the console printed " + line);
            }
        }
        check(consoleLines > 0, "the console printed nothing");
        check(captured.toString().contains("INFO="), "the counter should still see INFO");
    }

    static void filtersChangeWhileProducersLog() throws Exception {
        Map<String, Long> before = EventGenerator.producedSnapshot();
        try (LogManager m = new LogManager(1 << 20, FIXED)) {
            m.configure("root=TRACE");  // every event is built and dispatched, so every source runs at one speed
            CountingAppender counter = new CountingAppender();
            MemoryAppender dns = new MemoryAppender("dns");
            MemoryAppender waf = new MemoryAppender("waf");
            m.root().addAppender(counter);
            m.getLogger("dns").addAppender(dns);
            m.getLogger("waf").addAppender(waf);
            List<Thread> producers = new ArrayList<>();
            long seed = 62;
            for (String source : List.of("auth", "waf", "edr", "dns")) {
                producers.add(new Thread(new EventGenerator(source, 100_000, seed++, m)));
            }
            producers.forEach(Thread::start);

            long[] changedAt = new long[2];  // the last sequence number taken before each change
            for (int phase = 0; phase < 2; phase++) {
                while (m.stats().get("created") < 10_000L * (phase + 1)) {  // early: 380,000 events still to come
                    Thread.sleep(1);
                }
                if (phase == 0) {
                    m.setFilters(Set.of("dns"), null);  // mute dns
                } else {
                    m.setFilters(Set.of(), "security");  // only security events, from every source
                }
                changedAt[phase] = m.stats().get("created");
                check(producers.get(3).isAlive(), "the producers finished before the filters changed");
            }
            for (Thread t : producers) {
                t.join();
            }

            for (LogEvent e : dns.snapshot()) {  // muted, then only security: audit events pass both (Problem 4)
                check(e.seq() <= changedAt[0] || e.hasTag("security"),
                        "dns event " + e.seq() + " got through the filters");
            }
            for (LogEvent e : waf.snapshot()) {
                check(e.seq() <= changedAt[1] || e.hasTag("security"), "untagged waf event " + e.seq() + " got through");
            }
            // Every event is still either filtered or delivered: none vanished in the change.
            Map<String, Long> after = EventGenerator.producedSnapshot();
            long deadline = System.currentTimeMillis() + 5000;
            for (String source : List.of("auth", "waf", "edr", "dns")) {
                long produced = after.get(source) - before.getOrDefault(source, 0L);
                while (m.filteredBySource().getOrDefault(source, 0L) + counter.bySource().getOrDefault(source, 0L) < produced
                        && System.currentTimeMillis() < deadline) {
                    Thread.sleep(5);
                }
                eq(produced, m.filteredBySource().getOrDefault(source, 0L) + counter.bySource().getOrDefault(source, 0L));
            }
        }
    }

    // keep imports used
    @SuppressWarnings("unused")
    /**
     * Problem 3: close() used to interrupt the worker and lose whatever was still queued, without
     * counting it. A slow console builds a backlog; close() must deliver all of it.
     */
    static void closeDeliversEverythingQueued() {
        int n = 50_000;
        LogManager m = new LogManager(n, FIXED);
        CountingAppender counter = new CountingAppender();
        m.root().addAppender(counter);
        m.root().addAppender(new ConsoleAppender("console", new PatternFormatter(), new PrintStream(new ByteArrayOutputStream())));
        Logger l = m.getLogger("edr");
        for (int i = 0; i < n; i++) {
            l.info("edr", "event " + i);
        }
        check(m.stats().get("delivered") < n, "the worker kept up, so nothing was queued at close; raise n");
        m.close();
        eq(0L, m.stats().get("dropped_queue_full"));
        eq((long) n, m.stats().get("delivered"));
        eq((long) n, counter.bySource().get("edr"));
    }

    /**
     * Problem 4: events tagged security are audit records. A logger level, an appender threshold
     * and both runtime filters would each drop these events, but none may drop an audit event.
     */
    static void auditEventsPassEveryFilter() throws Exception {
        try (LogManager m = new LogManager(1024, FIXED)) {
            m.configure("root=FATAL");
            MemoryAppender mem = new MemoryAppender("mem");
            m.root().addAppender(mem);
            m.setAppenderLevel("mem", Level.FATAL);
            m.setFilters(Set.of("dns"), "page");
            Logger dns = m.getLogger("dns");
            Logger waf = m.getLogger("waf");
            dns.log(Level.TRACE, "dns", "query to newly registered domain", Set.of("security"), Map.of());
            dns.log(Level.ERROR, "dns", "resolver down", Set.of("page"), Map.of());     // below the level
            dns.log(Level.FATAL, "dns", "resolver gone", Set.of("page"), Map.of());     // muted source
            waf.log(Level.FATAL, "waf", "worker restarted", Set.of(), Map.of());        // not tagged page
            waf.log(Level.DEBUG, "waf", "cache miss", Set.of("page"), Map.of());        // below the level
            waf.log(Level.FATAL, "waf", "worker crashed", Set.of("page"), Map.of());
            awaitSize(mem, 2);
            eq(List.of("query to newly registered domain", "worker crashed"), mem.snapshot().stream().map(LogEvent::message).toList());
            eq(Map.of("dns", 2L, "waf", 2L), m.filteredBySource());  // only the security tag lets an event through
        }
    }

    /**
     * Problem 4: audit events are counted where they are produced and where they are delivered,
     * per source. With no load, the two must match, and must match a count of the delivered events.
     */
    static void auditEventsAreCountedPerSource() {
        Map<String, Long> before = new java.util.TreeMap<>(EventGenerator.PRODUCED_AUDIT);
        Map<String, Long> producedBefore = EventGenerator.producedSnapshot();
        LogManager m = new LogManager(1 << 16, FIXED);
        CountingAppender counter = new CountingAppender();
        MemoryAppender mem = new MemoryAppender("mem");
        m.root().addAppender(counter);
        m.root().addAppender(mem);
        long seed = 7;
        for (String source : List.of("auth", "waf", "edr", "dns")) {
            new EventGenerator(source, 5_000, seed++, m).run();
        }
        m.close();
        Map<String, Long> seen = new java.util.TreeMap<>();
        for (LogEvent e : mem.snapshot()) {
            if (e.hasTag("security")) {
                seen.merge(e.source(), 1L, Long::sum);
            }
        }
        for (String source : List.of("auth", "waf", "edr", "dns")) {
            long produced = EventGenerator.PRODUCED_AUDIT.get(source) - before.getOrDefault(source, 0L);
            long all = EventGenerator.producedSnapshot().get(source) - producedBefore.getOrDefault(source, 0L);
            check(produced > 0 && produced < all, source + ": " + produced + " audit events of " + all);
            eq(produced, counter.auditBySource.get(source));
            eq(seen.get(source), counter.auditBySource.get(source));
        }
    }

    /**
     * Problem 4 under load: 4 producers log every event into an 8-slot queue, so most events are
     * dropped. No audit event may be, and each source's audit events must arrive in the order
     * that source produced them.
     */
    static void fullQueueDropsNoAuditEvent() throws Exception {
        Map<String, Long> before = new java.util.TreeMap<>(EventGenerator.PRODUCED_AUDIT);
        LogManager m = new LogManager(8, FIXED);
        m.configure("root=TRACE");
        CountingAppender counter = new CountingAppender();
        MemoryAppender mem = new MemoryAppender("mem");
        m.root().addAppender(counter);
        m.root().addAppender(mem);
        List<String> sources = List.of("auth", "waf", "edr", "dns");
        List<Thread> producers = new ArrayList<>();
        long seed = 11;
        for (String source : sources) {
            producers.add(new Thread(new EventGenerator(source, 20_000, seed++, m)));
        }
        producers.forEach(Thread::start);
        for (Thread t : producers) {
            t.join();
        }
        m.close();
        check(m.stats().get("dropped_queue_full") > 0, "the queue never filled, so this proves nothing");
        Map<String, Long> lastSeq = new java.util.HashMap<>();
        for (LogEvent e : mem.snapshot()) {
            if (e.hasTag("security")) {
                long prev = lastSeq.getOrDefault(e.source(), -1L);
                check(e.seq() > prev, e.source() + " audit event " + e.seq() + " arrived after " + prev);
                lastSeq.put(e.source(), e.seq());
            }
        }
        for (String source : sources) {
            long produced = EventGenerator.PRODUCED_AUDIT.get(source) - before.getOrDefault(source, 0L);
            eq(source + "=" + produced, source + "=" + counter.auditBySource.get(source));
        }
    }

    /**
     * Problem 4: the summary shows, per source, how many audit events were produced and how many
     * of them never arrived. The counters are global to the JVM, so this compares the printed
     * numbers with the counters rather than expecting zero.
     */
    static void summaryPrintsAuditCounts() throws Exception {
        LogManager m = new LogManager(1 << 16, FIXED);
        CountingAppender counter = new CountingAppender();
        m.root().addAppender(counter);
        long seed = 3;
        for (String source : List.of("auth", "waf", "edr", "dns")) {
            new EventGenerator(source, 1_000, seed++, m).run();
        }
        m.close();
        ByteArrayOutputStream captured = new ByteArrayOutputStream();
        PrintStream stdout = System.out;
        System.setOut(new PrintStream(captured, true));
        try {
            Main.printSummary(m, counter);
        } finally {
            System.setOut(stdout);
        }
        String out = captured.toString();
        check(out.contains("unaccounted  audit  audit lost"), "no audit columns in\n" + out);
        Map<String, String[]> rows = new java.util.HashMap<>();
        String lostLine = "";
        for (String line : out.split("\\R")) {
            String[] cols = line.trim().split("\\s+");
            rows.put(cols[0], cols);
            lostLine = line.startsWith("audit lost total: ") ? line : lostLine;
        }
        long lostTotal = 0;
        for (String source : List.of("auth", "waf", "edr", "dns")) {
            String[] cols = rows.get(source);
            long audit = EventGenerator.PRODUCED_AUDIT.get(source);
            long lost = audit - counter.auditBySource.get(source);
            check(counter.auditBySource.get(source) > 0, source + " delivered no audit events");
            eq(source + " audit=" + audit + " lost=" + lost, source + " audit=" + cols[5] + " lost=" + cols[6]);
            lostTotal += lost;
        }
        eq("audit lost total: " + lostTotal, lostLine);
    }

    private static final List<Object> UNUSED = new ArrayList<>(List.of(new PrintStream(new ByteArrayOutputStream())));
}
