package hongbao;

import java.util.concurrent.locks.LockSupport;

/**
 * Stands in for the anti-fraud service that every grab must call before money moves.
 * In production it's a remote call; here it just takes {@code latencyNanos}.
 */
public final class RiskCheck {
    private final long latencyNanos;

    public RiskCheck(long latencyNanos) {
        this.latencyNanos = latencyNanos;
    }

    /** Blocks for the call's latency. Every user passes in this simulation. */
    public void check(String userId) {
        if (latencyNanos > 0) {
            LockSupport.parkNanos(latencyNanos);
        }
    }
}
