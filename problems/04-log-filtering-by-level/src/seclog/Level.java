package seclog;

import java.util.Locale;

/**
 * Log levels. Each level has a numeric severity; higher is more severe.
 *
 * NOTICE was added in 3.2 for syslog compatibility (RFC 5424 severity 5).
 *
 * Declared in severity order, because an enum's {@code compareTo} and the order of an
 * {@code EnumMap} or {@code TreeMap} follow the declaration. Compare thresholds with
 * {@link #isAtLeast}, which uses the severity itself.
 */
public enum Level {
    TRACE(100),
    DEBUG(200),
    INFO(300),
    NOTICE(350),
    WARN(400),
    ERROR(500),
    FATAL(600);

    private final int severity;

    Level(int severity) {
        this.severity = severity;
    }

    public int severity() {
        return severity;
    }

    /** True if this level is at least as severe as {@code other}. */
    public boolean isAtLeast(Level other) {
        return this.severity >= other.severity;
    }

    /** Parses a level name, case-insensitively. Accepts "WARNING" for WARN. */
    public static Level parse(String s) {
        String n = s.trim().toUpperCase(Locale.ROOT);
        if (n.equals("WARNING")) {
            return WARN;
        }
        return Level.valueOf(n);
    }
}
