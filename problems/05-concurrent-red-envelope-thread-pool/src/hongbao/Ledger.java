package hongbao;

import java.util.HashMap;
import java.util.Map;

/** User wallet balances, in fen. Grabs and refunds are credited here. */
public final class Ledger {
    private final Map<String, Long> balances = new HashMap<>();

    public void credit(String userId, long fen) {
        long before = balances.getOrDefault(userId, 0L);
        balances.put(userId, before + fen);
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
