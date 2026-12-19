package hongbao;

import java.util.Random;

/**
 * Decides how much each grab gets, using the "double the mean" rule that red-envelope
 * products use: each share is random between CNY 0.01 and twice the mean of what is left,
 * so early and late grabbers have the same expected share. The last share takes the rest,
 * so the shares always add up to the envelope's total. Integer fen only: no floating point.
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
        // At most twice the mean, and never so much that someone still to come gets less than 1 fen.
        // An envelope always holds at least 1 fen per share left, so max is at least 1.
        long max = Math.min(remainingFen * 2 / remainingCount, remainingFen - (remainingCount - 1));
        return 1 + random.nextLong(max);  // uniform in [1, max]
    }
}
