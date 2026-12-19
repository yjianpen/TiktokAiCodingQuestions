package hongbao;

import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Future;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Accepts grab requests and runs them on a worker pool, like the HTTP handler in front of
 * {@link EnvelopeService}. The caller gets a {@link Future} for each tap. When the queue is
 * full, the tap is answered {@code BUSY} at once instead of waiting.
 */
public final class GrabServer implements AutoCloseable {
    /**
     * Taps each worker may have waiting: at about 0.2 ms a tap, 500 is 100 ms of backlog,
     * so no accepted tap waits much longer than that for a worker.
     */
    static final int QUEUE_PER_THREAD = 500;

    /** Worker threads are named {@code hongbao-grab-1}, {@code hongbao-grab-2}, and so on. */
    static final String WORKER_NAME = "hongbao-grab-";

    /** How long {@link #close()} waits for accepted taps: a full queue drains in about 100 ms. */
    static final long CLOSE_LIMIT_MS = 1000;

    private final EnvelopeService service;
    private final ExecutorService pool;

    public GrabServer(EnvelopeService service, int threads) {
        this.service = service;
        AtomicInteger workers = new AtomicInteger();
        this.pool = new ThreadPoolExecutor(
                threads, threads,                      // a fixed size: idle workers are cheap, new ones are not
                0, TimeUnit.MILLISECONDS,              // never time out, since the size is fixed
                new ArrayBlockingQueue<>(threads * QUEUE_PER_THREAD),  // bounded, so memory is too
                // Named, so a thread dump or a log line during an incident says what each thread is.
                task -> new Thread(task, WORKER_NAME + workers.incrementAndGet()),
                new ThreadPoolExecutor.AbortPolicy()); // full: throw, and submit answers BUSY
    }

    public Future<GrabResult> submit(String envelopeId, String userId) {
        try {
            return pool.submit(() -> service.grab(envelopeId, userId));
        } catch (RejectedExecutionException full) {
            return CompletableFuture.completedFuture(GrabResult.of(GrabResult.Status.BUSY));
        }
    }

    /** Requests waiting for a worker. */
    public int queueDepth() {
        return ((ThreadPoolExecutor) pool).getQueue().size();
    }

    /**
     * Stops taking taps and lets the accepted ones finish, for up to {@link #CLOSE_LIMIT_MS}.
     * After that, running taps are interrupted and queued ones cancelled, so no caller of
     * {@link Future#get()} waits forever.
     */
    @Override
    public void close() {
        pool.shutdown();  // new taps now answer BUSY; queued ones still run
        try {
            if (pool.awaitTermination(CLOSE_LIMIT_MS, TimeUnit.MILLISECONDS)) {
                return;
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();  // keep the caller's interrupt, and stop now
        }
        for (Runnable queued : pool.shutdownNow()) {
            ((Future<?>) queued).cancel(false);
        }
    }
}
