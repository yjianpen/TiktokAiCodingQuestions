package hongbao;

import java.time.Instant;
import java.util.HashSet;
import java.util.Set;

/** One red envelope: a total amount split into a fixed number of shares. */
public final class RedEnvelope {
    final String id;
    final String senderId;
    final long totalFen;
    final int totalCount;
    final Instant expiresAt;

    long remainingFen;
    int remainingCount;
    boolean refunded;
    final Set<String> grabbedBy = new HashSet<>();

    RedEnvelope(String id, String senderId, long totalFen, int totalCount, Instant expiresAt) {
        if (totalCount < 1 || totalFen < totalCount) {
            throw new IllegalArgumentException("each of " + totalCount + " shares needs at least CNY 0.01, total is " + Money.yuan(totalFen));
        }
        this.id = id;
        this.senderId = senderId;
        this.totalFen = totalFen;
        this.totalCount = totalCount;
        this.expiresAt = expiresAt;
        this.remainingFen = totalFen;
        this.remainingCount = totalCount;
    }

    boolean isExpired(Instant now) {
        return !now.isBefore(expiresAt);
    }

    public long remainingFen() { return remainingFen; }

    public int remainingCount() { return remainingCount; }

    public boolean refunded() { return refunded; }
}
