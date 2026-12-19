package seclog;

/** Turns an event into one line of text. */
public interface Formatter {
    String format(LogEvent event);
}
