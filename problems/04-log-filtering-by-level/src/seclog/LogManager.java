package seclog;

import java.time.Clock;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.LongAdder;

/** Owns the logger hierarchy and the async dispatcher. One per process. */
public final class LogManager implements AutoCloseable {
    public static final String ROOT = "root";
    public static final int DEFAULT_QUEUE_CAPACITY = 65_536;
    /** Events with this tag are audit records: no level, threshold or filter may drop them. */
    public static final String AUDIT_TAG = "security";

    private final ConcurrentHashMap<String, Logger> loggers = new ConcurrentHashMap<>();
    private final Logger root;
    private final AsyncDispatcher dispatcher;
    private final Clock clock;
    private final AtomicLong seq = new AtomicLong();
    private final ConcurrentHashMap<String, LongAdder> filtered = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, Level> appenderLevels = new ConcurrentHashMap<>();
    /** The on-call analyst's filters: one immutable snapshot, replaced whole by setFilters. */
    private record Filters(Set<String> mutedSources, String onlyTag) {}
    private volatile Filters filters = new Filters(Set.of(), null);
    private volatile boolean closed;

    public LogManager(int queueCapacity, Clock clock) {
        this.clock = clock;
        this.dispatcher = new AsyncDispatcher(queueCapacity);
        this.root = new Logger(ROOT, null, this);
        this.root.setLevel(Level.INFO);
        loggers.put(ROOT, root);
    }

    public LogManager() {
        this(DEFAULT_QUEUE_CAPACITY, Clock.systemUTC());
    }

    public Logger root() {
        return root;
    }

    /** Returns the logger for a dotted name, creating it and its ancestors. */
    public Logger getLogger(String name) {
        if (name == null || name.isEmpty() || name.equals(ROOT)) {
            return root;
        }
        Logger existing = loggers.get(name);
        if (existing != null) {
            return existing;
        }
        int dot = name.lastIndexOf('.');
        Logger parent = dot < 0 ? root : getLogger(name.substring(0, dot));
        return loggers.computeIfAbsent(name, n -> new Logger(n, parent, this));
    }

    /**
     * Applies a level spec such as {@code "root=INFO,auth=DEBUG,waf.rules=WARN"}.
     * {@code name=inherit} clears a logger's own level.
     */
    public void configure(String spec) {
        if (spec == null || spec.isBlank()) {
            return;
        }
        for (String part : spec.split(",")) {
            String[] kv = part.trim().split("=", 2);
            if (kv.length != 2) {
                throw new IllegalArgumentException("bad level spec: " + part);
            }
            Logger l = getLogger(kv[0].trim());
            String v = kv[1].trim();
            l.setLevel(v.equalsIgnoreCase("inherit") ? null : Level.parse(v));
        }
    }

    Clock clock() { return clock; }

    long nextSeq() { return seq.incrementAndGet(); }

    /**
     * Sets the minimum level the appender with this name receives, on top of the loggers'
     * levels; {@code null} removes it. Safe to call while producers are logging.
     */
    public void setAppenderLevel(String appenderName, Level min) {
        if (min == null) {
            appenderLevels.remove(appenderName);
        } else {
            appenderLevels.put(appenderName, min);
        }
    }

    /**
     * Replaces the runtime filters, without a restart: events from a muted source, and events
     * without {@code onlyTag} (when it isn't null), are counted as filtered and not delivered.
     * {@code setFilters(Set.of(), null)} clears them. Safe to call while producers are logging.
     */
    public void setFilters(Set<String> mutedSources, String onlyTag) {
        filters = new Filters(Set.copyOf(mutedSources), onlyTag);
    }

    void dispatch(LogEvent event, List<Appender> targets) {
        Filters f = filters;  // read once, so this event sees one whole filter: the old or the new
        boolean audit = event.hasTag(AUDIT_TAG);
        if (!audit && (f.mutedSources().contains(event.source()) || (f.onlyTag() != null && !event.hasTag(f.onlyTag())))) {
            recordFiltered(event.source());
            return;
        }
        List<Appender> wanted = new ArrayList<>(targets.size());
        for (Appender a : targets) {
            Level min = appenderLevels.get(a.name());
            if (audit || min == null || event.level().isAtLeast(min)) {
                wanted.add(a);
            }
        }
        dispatcher.submit(event, wanted);
    }

    void recordFiltered(String source) {
        filtered.computeIfAbsent(source, k -> new LongAdder()).increment();
    }

    /** Snapshot of internal counters for the shutdown summary. */
    public Map<String, Long> stats() {
        Map<String, Long> m = new TreeMap<>();
        m.put("created", seq.get());
        m.put("delivered", dispatcher.delivered());
        m.put("dropped_queue_full", dispatcher.dropped());
        m.put("appender_errors", dispatcher.appenderErrors());
        m.put("filtered_by_level", filtered.values().stream().mapToLong(LongAdder::sum).sum());
        return m;
    }

    public Map<String, Long> filteredBySource() {
        Map<String, Long> m = new TreeMap<>();
        filtered.forEach((k, v) -> m.put(k, v.sum()));
        return m;
    }

    @Override
    public void close() {
        if (closed) {
            return;
        }
        closed = true;
        dispatcher.shutdown();
        for (Logger l : loggers.values()) {
            for (Appender a : l.appenders()) {
                a.close();
            }
        }
    }
}
