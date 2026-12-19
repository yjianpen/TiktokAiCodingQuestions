package seclog;

import java.time.Clock;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * A named logger. Names are dotted ("waf.rules"); a logger without its own
 * level inherits the nearest ancestor's. Events go to this logger's appenders
 * and, while {@code additive} is true, to every ancestor's appenders too.
 */
public final class Logger {
    private final String name;
    private final Logger parent;
    private final LogManager manager;
    private final List<Appender> appenders = new CopyOnWriteArrayList<>();
    private volatile Level level; // null = inherit
    private volatile boolean additive = true;

    Logger(String name, Logger parent, LogManager manager) {
        this.name = name;
        this.parent = parent;
        this.manager = manager;
    }

    public String name() { return name; }
    public Logger parent() { return parent; }
    public Level level() { return level; }

    public void setLevel(Level level) { this.level = level; }
    public void setAdditive(boolean additive) { this.additive = additive; }

    public void addAppender(Appender a) { appenders.add(a); }
    public boolean removeAppender(String appenderName) {
        return appenders.removeIf(a -> a.name().equals(appenderName));
    }
    public List<Appender> appenders() { return Collections.unmodifiableList(appenders); }

    /** The level in force for this logger, walking up the hierarchy. */
    public Level effectiveLevel() {
        for (Logger l = this; l != null; l = l.parent) {
            Level lv = l.level;
            if (lv != null) {
                return lv;
            }
        }
        return Level.INFO;
    }

    public boolean isEnabled(Level lvl) {
        return lvl.isAtLeast(effectiveLevel());
    }

    public void log(Level lvl, String source, String message, Set<String> tags, Map<String, String> fields) {
        if (!isEnabled(lvl) && !tags.contains(LogManager.AUDIT_TAG)) {
            manager.recordFiltered(source);
            return;
        }
        Clock clock = manager.clock();
        LogEvent event = LogEvent.builder()
                .seq(manager.nextSeq())
                .timestamp(clock.instant())
                .level(lvl)
                .logger(name)
                .source(source)
                .message(message)
                .tags(tags)
                .build();
        LogEvent withFields = fields.isEmpty() ? event : addFields(event, fields);
        manager.dispatch(withFields, collectAppenders());
    }

    public void log(Level lvl, String source, String message) {
        log(lvl, source, message, Set.of(), Map.of());
    }

    public void info(String source, String message) { log(Level.INFO, source, message); }
    public void notice(String source, String message) { log(Level.NOTICE, source, message); }
    public void warn(String source, String message) { log(Level.WARN, source, message); }
    public void error(String source, String message) { log(Level.ERROR, source, message); }

    private List<Appender> collectAppenders() {
        List<Appender> out = new ArrayList<>(appenders);
        Logger l = this;
        while (l.additive && l.parent != null) {
            l = l.parent;
            out.addAll(l.appenders);
        }
        return out;
    }

    private static LogEvent addFields(LogEvent e, Map<String, String> fields) {
        LogEvent.Builder b = LogEvent.builder()
                .seq(e.seq()).timestamp(e.timestamp()).level(e.level()).logger(e.logger())
                .source(e.source()).thread(e.thread()).message(e.message()).tags(e.tags());
        e.fields().forEach(b::field);
        fields.forEach(b::field);
        return b.build();
    }

    @Override
    public String toString() {
        return "Logger{" + name + ", level=" + level + ", effective=" + effectiveLevel() + "}";
    }
}
