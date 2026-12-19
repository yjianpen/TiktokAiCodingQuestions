package hongbao;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/** User wallet balances, in fen. Grabs and refunds are credited here, from many threads. */
public final class Ledger {
    private final Map<String, Long> balances = new ConcurrentHashMap<>();

    /** Adds {@code fen} to the user's balance in one atomic step, even if other threads credit the same user. */
    public void credit(String userId, long fen) {
        balances.merge(userId, fen, Long::sum);
    }

    public long balance(String userId) {
        return balances.getOrDefault(userId, 0L);
    }

    /** The sum of every balance. */
    public long total() {
        long total = 0;
        for (long fen : balances.values()) {
            total += fen;
        }
        return total;
    }
}
