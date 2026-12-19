package hongbao;

/** Amounts are held in fen (1/100 of a yuan) as {@code long}. */
public final class Money {
    private Money() {}

    /** Renders fen as yuan, e.g. 123456 as "CNY 1,234.56" and -5 as "-CNY 0.05". */
    public static String yuan(long fen) {
        String sign = fen < 0 ? "-" : "";
        long abs = Math.abs(fen);
        return String.format("%sCNY %,d.%02d", sign, abs / 100, abs % 100);
    }
}
