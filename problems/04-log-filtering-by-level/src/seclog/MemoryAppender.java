package seclog;

import java.util.ArrayList;
import java.util.List;

/** Keeps events in memory. Used by tests and by the summary at shutdown. */
public final class MemoryAppender implements Appender {
    private final String name;
    private final List<LogEvent> events = new ArrayList<>();

    public MemoryAppender(String name) {
        this.name = name;
    }

    @Override
    public String name() {
        return name;
    }

    @Override
    public synchronized void append(LogEvent event) {
        events.add(event);
    }

    public synchronized List<LogEvent> snapshot() {
        return new ArrayList<>(events);
    }

    public synchronized int size() {
        return events.size();
    }

    public synchronized void clear() {
        events.clear();
    }
}
