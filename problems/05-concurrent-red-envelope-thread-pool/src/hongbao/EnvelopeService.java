package hongbao;

import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Creates envelopes, handles grabs and refunds what is left of expired envelopes.
 * {@link GrabServer} calls {@link #grab} from many threads at once; a single sweeper
 * thread calls {@link #refundExpired}.
 */
public final class EnvelopeService {
    private final Map<String, RedEnvelope> envelopes = new ConcurrentHashMap<>();
    private final AtomicLong nextId = new AtomicLong(1);
    private final AtomicLong refundedFen = new AtomicLong();
    private final AtomicLong grabsHandled = new AtomicLong();
    private final Ledger ledger;
    private final Splitter splitter;
    private final RiskCheck risk;

    public EnvelopeService(Ledger ledger, Splitter splitter, RiskCheck risk) {
        this.ledger = ledger;
        this.splitter = splitter;
        this.risk = risk;
    }

    /** Creates an envelope and returns its id. The sender has already paid {@code totalFen}. */
    public String create(String senderId, long totalFen, int count, Instant expiresAt) {
        String id = "E" + nextId.getAndIncrement();
        envelopes.put(id, new RedEnvelope(id, senderId, totalFen, count, expiresAt));
        return id;
    }

    public RedEnvelope get(String envelopeId) {
        return envelopes.get(envelopeId);
    }

    /** One tap on an envelope by one user. */
    public GrabResult grab(String envelopeId, String userId) {
        grabsHandled.incrementAndGet();
        RedEnvelope env = envelopes.get(envelopeId);
        if (env == null) {
            return GrabResult.of(GrabResult.Status.NOT_FOUND);
        }
        // A remote call: made before taking the envelope's lock, so no grab ever waits on
        // another user's risk check.
        risk.check(userId);
        long share;
        synchronized (env) {  // check and take a share in one step, per envelope
            if (env.refunded) {
                return GrabResult.of(GrabResult.Status.EXPIRED);
            }
            if (env.grabbedBy.contains(userId)) {
                return GrabResult.of(GrabResult.Status.ALREADY_GRABBED);
            }
            if (env.remainingCount <= 0) {
                return GrabResult.of(GrabResult.Status.SOLD_OUT);
            }
            share = splitter.nextShare(env.remainingFen, env.remainingCount);
            env.remainingFen -= share;
            env.remainingCount--;
            env.grabbedBy.add(userId);
        }
        ledger.credit(userId, share);
        return GrabResult.ok(share);
    }

    /** Refunds what is left of every envelope expired at {@code now} to its sender. Returns the fen refunded. */
    public long refundExpired(Instant now) {
        long total = 0;
        for (RedEnvelope env : envelopes.values()) {
            if (!env.isExpired(now)) {
                continue;
            }
            long refund;
            synchronized (env) {  // the lock grab() takes: each grab is wholly before or after this
                if (env.refunded) {
                    continue;
                }
                refund = env.remainingFen;
                env.remainingFen = 0;
                env.refunded = true;
            }
            if (refund > 0) {
                ledger.credit(env.senderId, refund);
                total += refund;
            }
        }
        refundedFen.addAndGet(total);
        return total;
    }

    /** Calls to {@link #grab} so far, whatever their result. */
    public long grabsHandled() {
        return grabsHandled.get();
    }

    /** Fen refunded so far, across every call to {@link #refundExpired}. */
    public long refundedFen() {
        return refundedFen.get();
    }
}
