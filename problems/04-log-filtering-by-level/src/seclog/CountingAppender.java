package seclog;

import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.LongAdder;

/** Counts delivered events per source and per level. */
public final class CountingAppender implements Appender {
    private final ConcurrentHashMap<String, LongAdder> bySource = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<Level, LongAdder> byLevel = new ConcurrentHashMap<>();

    @Override
    public String name() {
        return "counter";
    }

    @Override
    public void append(LogEvent e) {
        bySource.computeIfAbsent(e.source(), k -> new LongAdder()).increment();
        byLevel.computeIfAbsent(e.level(), k -> new LongAdder()).increment();
    }

    public Map<String, Long> bySource() {
        Map<String, Long> out = new TreeMap<>();
        bySource.forEach((k, v) -> out.put(k, v.sum()));
        return out;
    }

    public Map<Level, Long> byLevel() {
        Map<Level, Long> out = new TreeMap<>();
        byLevel.forEach((k, v) -> out.put(k, v.sum()));
        return out;
    }

    public long total() {
        return bySource.values().stream().mapToLong(LongAdder::sum).sum();
    }
}
