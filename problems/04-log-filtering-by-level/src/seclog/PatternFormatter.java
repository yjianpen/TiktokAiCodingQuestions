package seclog;

import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.Map;

/**
 * Formats events with a printf-like pattern:
 * <pre>
 *   %d  timestamp (ISO-8601, UTC)    %l  level, padded to 6
 *   %c  logger name                  %s  source
 *   %t  thread                       %m  message
 *   %g  tags as [a,b]                %f  fields as k=v k=v
 *   %n  sequence number              %%  literal percent
 * </pre>
 */
public final class PatternFormatter implements Formatter {
    public static final String DEFAULT = "%d %l %s [%t] %c: %m %f";
    private static final DateTimeFormatter TS = DateTimeFormatter.ISO_INSTANT.withZone(ZoneOffset.UTC);

    private final String pattern;

    public PatternFormatter(String pattern) {
        this.pattern = pattern;
    }

    public PatternFormatter() {
        this(DEFAULT);
    }

    @Override
    public String format(LogEvent e) {
        StringBuilder out = new StringBuilder(pattern.length() + 64);
        for (int i = 0; i < pattern.length(); i++) {
            char ch = pattern.charAt(i);
            if (ch != '%' || i == pattern.length() - 1) {
                out.append(ch);
                continue;
            }
            char code = pattern.charAt(++i);
            switch (code) {
                case 'd' -> out.append(TS.format(e.timestamp()));
                case 'l' -> out.append(String.format("%-6s", e.level()));
                case 'c' -> out.append(e.logger());
                case 's' -> out.append(e.source());
                case 't' -> out.append(e.thread());
                case 'm' -> out.append(e.message());
                case 'g' -> out.append(e.tags().isEmpty() ? "" : "[" + String.join(",", e.tags()) + "]");
                case 'f' -> appendFields(out, e.fields());
                case 'n' -> out.append(e.seq());
                case '%' -> out.append('%');
                default -> out.append('%').append(code);
            }
        }
        return out.toString().stripTrailing();
    }

    private static void appendFields(StringBuilder out, Map<String, String> fields) {
        boolean first = true;
        for (Map.Entry<String, String> f : fields.entrySet()) {
            if (!first) out.append(' ');
            out.append(f.getKey()).append('=').append(f.getValue());
            first = false;
        }
    }
}
