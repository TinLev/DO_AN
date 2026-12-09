function [x_hat, gain] = aqm_kalman(z, q, r)
%AQM_KALMAN Scalar Kalman filter with a random-walk state model.
%   Same recursion as firmware/lib/signal_processing/kalman_filter.cpp:
%       P = P + q;  K = P / (P + r);  x = x + K * (z - x);  P = (1 - K) * P
%   The first sample initialises the state. `gain` is K at every step.

    z = z(:);
    x_hat = zeros(size(z));
    gain = zeros(size(z));

    x = z(1);
    p = r;
    x_hat(1) = x;
    gain(1) = 1;
    for k = 2:numel(z)
        p = p + q;
        K = p / (p + r);
        x = x + K * (z(k) - x);
        p = (1 - K) * p;
        x_hat(k) = x;
        gain(k) = K;
    end
end
