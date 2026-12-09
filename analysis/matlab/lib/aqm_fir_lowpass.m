function h = aqm_fir_lowpass(n_taps, cutoff_hz, fs)
%AQM_FIR_LOWPASS Linear-phase FIR low-pass by the window method (Hamming).
%   h = AQM_FIR_LOWPASS(n_taps, cutoff_hz, fs) returns a row vector of taps
%   with unity gain at DC. Uses no toolbox functions.

    k = (0:n_taps - 1) - (n_taps - 1) / 2;
    wc = 2 * cutoff_hz / fs;                 % cutoff as a fraction of Nyquist

    ideal = wc * ones(size(k));              % limit of sin(pi*wc*k)/(pi*k) at k = 0
    nz = k ~= 0;
    ideal(nz) = sin(pi * wc * k(nz)) ./ (pi * k(nz));

    if n_taps > 1
        window = 0.54 - 0.46 * cos(2 * pi * (0:n_taps - 1) / (n_taps - 1));
    else
        window = 1;
    end

    h = ideal .* window;
    h = h / sum(h);
end
