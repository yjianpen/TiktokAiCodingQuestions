package seclog;

import java.time.Instant;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

/** One immutable log record. */
public final class LogEvent {
    private final long seq;
    private final Instant timestamp;
    private final Level level;
    private final String logger;
    private final String source;
    private final String thread;
    private final String message;
    private final Set<String> tags;
    private final Map<String, String> fields;

    private LogEvent(Builder b) {
        this.seq = b.seq;
        this.timestamp = b.timestamp;
        this.level = b.level;
        this.logger = b.logger;
        this.source = b.source;
        this.thread = b.thread;
        this.message = b.message;
        this.tags = Collections.unmodifiableSet(new TreeSet<>(b.tags));
        this.fields = Collections.unmodifiableMap(new LinkedHashMap<>(b.fields));
    }

    public long seq() { return seq; }
    public Instant timestamp() { return timestamp; }
    public Level level() { return level; }
    public String logger() { return logger; }
    /** The service that produced the event, e.g. "auth" or "waf". */
    public String source() { return source; }
    public String thread() { return thread; }
    public String message() { return message; }
    public Set<String> tags() { return tags; }
    public Map<String, String> fields() { return fields; }

    public boolean hasTag(String tag) {
        return tags.contains(tag);
    }

    @Override
    public String toString() {
        return "LogEvent{" + seq + " " + level + " " + logger + " " + message + "}";
    }

    public static Builder builder() {
        return new Builder();
    }

    public static final class Builder {
        private long seq;
        private Instant timestamp = Instant.EPOCH;
        private Level level = Level.INFO;
        private String logger = "root";
        private String source = "unknown";
        private String thread = Thread.currentThread().getName();
        private String message = "";
        private final Set<String> tags = new TreeSet<>();
        private final Map<String, String> fields = new LinkedHashMap<>();

        public Builder seq(long v) { this.seq = v; return this; }
        public Builder timestamp(Instant v) { this.timestamp = v; return this; }
        public Builder level(Level v) { this.level = v; return this; }
        public Builder logger(String v) { this.logger = v; return this; }
        public Builder source(String v) { this.source = v; return this; }
        public Builder thread(String v) { this.thread = v; return this; }
        public Builder message(String v) { this.message = v; return this; }
        public Builder tag(String v) { this.tags.add(v); return this; }
        public Builder tags(Iterable<String> vs) { for (String v : vs) tags.add(v); return this; }
        public Builder field(String k, String v) { this.fields.put(k, v); return this; }

        public LogEvent build() {
            return new LogEvent(this);
        }
    }
}
