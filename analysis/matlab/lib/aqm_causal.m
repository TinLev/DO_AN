function y = aqm_causal(b, a, x)
%AQM_CAUSAL Apply the filter b/a as it runs on the device, without the
%   start-up transient: the filter is first settled on the initial value.

    x = x(:);
    settle = 500;
    padded = [repmat(x(1), settle, 1); x];
    y = filter(b, a, padded);
    y = y(settle + 1:end);
end
