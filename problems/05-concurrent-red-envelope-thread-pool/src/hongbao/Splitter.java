package hongbao;

import java.util.Random;

/**
 * Decides how much each grab gets, using the "double the mean" rule that red-envelope
 * products use: each share is random between CNY 0.01 and twice the mean of what is left,
 * so early and late grabbers have the same expected share. The last share takes the rest,
 * so the shares always add up to the envelope's total.
 */
public final class Splitter {
    private final Random random;

    public Splitter(long seed) {
        this.random = new Random(seed);
    }

    /** The next share, in fen, of {@code remainingFen} split among {@code remainingCount} people. */
    public long nextShare(long remainingFen, int remainingCount) {
        if (remainingCount <= 1) {
            return remainingFen;
        }
        double meanYuan = remainingFen / 100.0 / remainingCount;
        double yuan = random.nextDouble() * meanYuan * 2;
        yuan = Math.max(0.01, yuan);
        return Math.round(yuan * 100);
    }
}
