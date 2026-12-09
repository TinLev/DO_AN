function H = aqm_freqresp(b, a, f, fs)
%AQM_FREQRESP Frequency response of the filter b/a at frequencies f (Hz).
%   H(f) = sum_k b(k) z^-k / sum_k a(k) z^-k,  z = exp(j*2*pi*f/fs).

    w = 2 * pi * f(:) / fs;
    numerator = exp(-1j * w * (0:numel(b) - 1)) * b(:);
    denominator = exp(-1j * w * (0:numel(a) - 1)) * a(:);
    H = numerator ./ denominator;
end
