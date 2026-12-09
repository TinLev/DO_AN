function [pxx, f] = aqm_psd(x, fs, segment_length)
%AQM_PSD One-sided power spectral density by Welch's method.
%   Hann window, 50 % overlap, averaged periodograms. Units: x^2 per Hz.
%   Uses no toolbox functions.

    x = x(:) - mean(x);
    segment_length = min(segment_length, numel(x));
    hop = floor(segment_length / 2);
    window = 0.5 - 0.5 * cos(2 * pi * (0:segment_length - 1)' / segment_length);
    scale = fs * sum(window .^ 2);

    n_segments = floor((numel(x) - segment_length) / hop) + 1;
    accumulated = zeros(segment_length, 1);
    for s = 1:n_segments
        first = (s - 1) * hop + 1;
        segment = x(first:first + segment_length - 1) .* window;
        accumulated = accumulated + abs(fft(segment)) .^ 2;
    end
    two_sided = accumulated / (n_segments * scale);

    half = floor(segment_length / 2) + 1;
    pxx = two_sided(1:half);
    pxx(2:end - 1) = 2 * pxx(2:end - 1);
    f = (0:half - 1)' * fs / segment_length;
end
