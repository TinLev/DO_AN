function y = aqm_slew_limit(x, max_rise, max_fall)
%AQM_SLEW_LIMIT Limit how fast the output follows the input (units per sample).
%   Same recursion as firmware/lib/signal_processing/slew_rate_limiter.h:
%   the first sample is taken as it is; afterwards the output moves towards
%   the input by at most max_rise upwards or max_fall downwards per sample.

    x = x(:);
    y = zeros(size(x));
    value = x(1);
    y(1) = value;
    for k = 2:numel(x)
        change = x(k) - value;
        value = value + min(max(change, -max_fall), max_rise);
        y(k) = value;
    end
end
