package seclog;

import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.LongAdder;

/**
 * Simulates one security service emitting events. Each generator runs on its
 * own thread; output is deterministic for a given seed.
 */
public final class EventGenerator implements Runnable {
    /** Ground truth: how many events each source tried to log. */
    public static final ConcurrentHashMap<String, LongAdder> PRODUCED = new ConcurrentHashMap<>();
    private static final ConcurrentHashMap<String, Long> producedAudit = new ConcurrentHashMap<>();
    /** Ground truth for Problem 4: how many audit events (tagged security) each source tried to log. */
    public static final Map<String, Long> PRODUCED_AUDIT = Collections.unmodifiableMap(producedAudit);

    private static final String[] USERS = {"alice", "bob", "carol", "dave", "erin", "svc-backup"};
    private static final String[] IPS = {"203.0.113.7", "198.51.100.4", "192.0.2.10", "10.1.4.22", "172.16.9.3"};

    private final String source;
    private final int count;
    private final long seed;
    private final LogManager manager;

    public EventGenerator(String source, int count, long seed, LogManager manager) {
        this.source = source;
        this.count = count;
        this.seed = seed;
        this.manager = manager;
    }

    @Override
    public void run() {
        Random rnd = new Random(seed);
        for (int i = 0; i < count; i++) {
            emit(rnd, i);
        }
    }

    private void emit(Random rnd, int i) {
        String user = USERS[rnd.nextInt(USERS.length)];
        String ip = IPS[rnd.nextInt(IPS.length)];
        int roll = rnd.nextInt(1000);
        Map<String, String> f = new HashMap<>();
        f.put("i", Integer.toString(i));
        Level level;
        String component;
        String message;
        Set<String> tags = Set.of();

        switch (source) {
            case "auth" -> {
                component = "auth.login";
                if (roll < 700) { level = Level.DEBUG; message = "session refreshed"; }
                else if (roll < 900) { level = Level.INFO; message = "login ok"; }
                else if (roll < 985) { level = Level.WARN; message = "login failed"; tags = Set.of("security"); }
                else { level = Level.ERROR; message = "account locked after repeated failures"; tags = Set.of("security", "page"); }
                f.put("user", user);
                f.put("src", ip);
            }
            case "waf" -> {
                component = roll < 500 ? "waf.edge" : "waf.rules";
                if (roll < 600) { level = Level.TRACE; message = "request inspected"; }
                else if (roll < 850) { level = Level.INFO; message = "request allowed"; }
                else if (roll < 960) { level = Level.NOTICE; message = "rule matched in monitor mode"; tags = Set.of("security"); }
                else { level = Level.WARN; message = "request blocked"; tags = Set.of("security"); }
                f.put("src", ip);
                f.put("rule", "R" + (900 + rnd.nextInt(40)));
            }
            case "edr" -> {
                component = "edr.process";
                if (roll < 800) { level = Level.DEBUG; message = "process started"; }
                else if (roll < 970) { level = Level.INFO; message = "signed binary executed"; }
                else if (roll < 995) { level = Level.ERROR; message = "unsigned binary executed from temp dir"; tags = Set.of("security"); }
                else { level = Level.FATAL; message = "credential dumping behavior detected"; tags = Set.of("security", "page"); }
                f.put("host", "wks-" + (100 + rnd.nextInt(50)));
            }
            default -> {
                component = source + ".resolver";
                if (roll < 900) { level = Level.DEBUG; message = "query resolved"; }
                else if (roll < 990) { level = Level.INFO; message = "cache miss"; }
                else { level = Level.NOTICE; message = "query to newly registered domain"; tags = Set.of("security"); }
                f.put("qname", "host" + rnd.nextInt(500) + ".example");
            }
        }
        PRODUCED.computeIfAbsent(source, k -> new LongAdder()).increment();
        if (tags.contains(LogManager.AUDIT_TAG)) {
            producedAudit.merge(source, 1L, Long::sum);
        }
        manager.getLogger(component).log(level, source, message, tags, f);
    }

    public static Map<String, Long> producedSnapshot() {
        Map<String, Long> m = new java.util.TreeMap<>();
        PRODUCED.forEach((k, v) -> m.put(k, v.sum()));
        return m;
    }
}
