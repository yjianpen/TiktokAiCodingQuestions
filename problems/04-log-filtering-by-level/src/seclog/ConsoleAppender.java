package seclog;

import java.io.PrintStream;

/** Writes formatted events to a PrintStream (stdout by default). */
public final class ConsoleAppender implements Appender {
    private final String name;
    private final Formatter formatter;
    private final PrintStream out;

    public ConsoleAppender(String name, Formatter formatter, PrintStream out) {
        this.name = name;
        this.formatter = formatter;
        this.out = out;
    }

    public ConsoleAppender(String name) {
        this(name, new PatternFormatter(), System.out);
    }

    @Override
    public String name() {
        return name;
    }

    @Override
    public void append(LogEvent event) {
        String line = formatter.format(event);
        synchronized (out) {
            out.println(line);
        }
    }

    @Override
    public void flush() {
        out.flush();
    }
}
