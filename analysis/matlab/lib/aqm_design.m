function design = aqm_design()
%AQM_DESIGN Filter design parameters shared by the analysis scripts.
%   Edit the values here; s02 (design), s03 (comparison) and s04 (export to
%   firmware) all read them, so the three always agree.

    design.fs = 1;                 % sample rate, Hz

    % Median pre-filter against impulses (window in samples).
    design.median_window = 5;

    % Moving average.
    design.ma_length = 10;

    % FIR low-pass, windowed sinc (Hamming).
    design.fir_length = 21;        % odd, so the delay is a whole number of samples
    design.fir_cutoff_hz = 0.02;

    % First-order IIR (exponential moving average): y += alpha * (x - y).
    design.ema_alpha = 0.12;

    % Scalar Kalman filter, random-walk model. s01 replaces these defaults
    % with values estimated from data (noise_params.mat).
    design.kalman_q = 4.0;         % process variance, ppm^2 per step
    design.kalman_r = 225.0;       % measurement variance, ppm^2

    params_file = fullfile(fileparts(fileparts(mfilename('fullpath'))), 'noise_params.mat');
    if exist(params_file, 'file')
        params = load(params_file);
        design.kalman_q = params.process_variance;
        design.kalman_r = params.measurement_variance;
    end

    % Slew-rate limiter ahead of the CO2 filter (ppm per sample at 1 Hz),
    % against breath plumes near the sensor. Same values as app_config.h.
    design.slew_rise = 1.0;
    design.slew_fall = 2.0;

    % FIR exported to the firmware for the PM2.5 channel.
    design.pm_fir_length = 9;
    design.pm_fir_cutoff_hz = 0.05;
end
