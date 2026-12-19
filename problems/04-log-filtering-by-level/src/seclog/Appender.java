package seclog;

/** Destination for log events. Implementations must be thread-safe. */
public interface Appender {
    String name();

    void append(LogEvent event);

    default void flush() {}

    default void close() {
        flush();
    }
}
