package hongbao;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.ThreadPoolExecutor;

/**
 * Accepts grab requests and runs them on a worker pool, like the HTTP handler in front of
 * {@link EnvelopeService}. The caller gets a {@link Future} for each tap.
 */
public final class GrabServer implements AutoCloseable {
    private final EnvelopeService service;
    private final ExecutorService pool;

    public GrabServer(EnvelopeService service, int threads) {
        this.service = service;
        this.pool = Executors.newFixedThreadPool(threads);
    }

    public Future<GrabResult> submit(String envelopeId, String userId) {
        return pool.submit(() -> service.grab(envelopeId, userId));
    }

    /** Requests waiting for a worker. */
    public int queueDepth() {
        return ((ThreadPoolExecutor) pool).getQueue().size();
    }

    @Override
    public void close() {
        pool.shutdown();
    }
}
