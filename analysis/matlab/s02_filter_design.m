%% s02 - Design of the candidate digital filters
% Designs the linear filters compared in the thesis and describes each one
% by its frequency response and its step response:
%   moving average, windowed-sinc FIR low-pass, first-order IIR (EMA), and
%   the steady state of the scalar Kalman filter (which is an EMA whose
%   coefficient follows from the noise variances found in s01).
%
% Parameters: lib/aqm_design.m.   Output: figures/s02_*.png and a table.

clear; close all;
addpath(fullfile(fileparts(mfilename('fullpath')), 'lib'));
style = aqm_style();
design = aqm_design();
fs = design.fs;

%% The filters as b/a coefficients
ma_b = ones(1, design.ma_length) / design.ma_length;
fir_b = aqm_fir_lowpass(design.fir_length, design.fir_cutoff_hz, fs);
ema_b = design.ema_alpha;
ema_a = [1, -(1 - design.ema_alpha)];

% Steady-state Kalman gain for a random walk: the a-priori variance solves
% P^2 - q*P - q*r = 0.
q = design.kalman_q;
r = design.kalman_r;
p_prior = (q + sqrt(q ^ 2 + 4 * q * r)) / 2;
kalman_gain = p_prior / (p_prior + r);
kal_b = kalman_gain;
kal_a = [1, -(1 - kalman_gain)];
fprintf('Kalman: Q = %.4f, R = %.2f -> steady-state gain K = %.4f\n', q, r, kalman_gain);

filters = {
    sprintf('Trung bình trượt N=%d', design.ma_length), ma_b, 1
    sprintf('FIR N=%d, fc=%.3g Hz', design.fir_length, design.fir_cutoff_hz), fir_b, 1
    sprintf('IIR bậc 1, \\alpha=%.2f', design.ema_alpha), ema_b, ema_a
    sprintf('Kalman xác lập, K=%.3f', kalman_gain), kal_b, kal_a
};
n_filters = size(filters, 1);

%% Figure 1 - magnitude response
f = logspace(-4, log10(fs / 2), 600)';
fig = figure('Position', [100 100 800 450]);
cutoff_hz = zeros(n_filters, 1);
for k = 1:n_filters
    magnitude_db = 20 * log10(abs(aqm_freqresp(filters{k, 2}, filters{k, 3}, f, fs)));
    semilogx(f, magnitude_db, 'Color', style.series(k, :)); hold on;
    below = find(magnitude_db <= -3, 1);
    if isempty(below)
        cutoff_hz(k) = NaN;
    else
        cutoff_hz(k) = f(below);
    end
end
plot([f(1) f(end)], [-3 -3], '--', 'Color', style.ink, 'LineWidth', 1);
ylim([-60 5]);
title('Đáp ứng biên độ (dB)');
xlabel('Tần số (Hz)');
legend([filters(:, 1); {'-3 dB'}], 'Location', 'southwest');
aqm_savefig(fig, 's02_magnitude_response');

%% Figure 2 - step response
n_step = 120;
step_input = ones(n_step, 1);
fig = figure('Position', [100 100 800 450]);
rise_90_s = zeros(n_filters, 1);
for k = 1:n_filters
    response = filter(filters{k, 2}, filters{k, 3}, step_input);
    plot((0:n_step - 1) / fs, response, 'Color', style.series(k, :)); hold on;
    rise_90_s(k) = (find(response >= 0.9, 1) - 1) / fs;
end
title('Đáp ứng bước');
xlabel('Thời gian (s)');
legend(filters(:, 1), 'Location', 'southeast');
aqm_savefig(fig, 's02_step_response');

%% Table - what each filter costs and buys
% Noise gain: output variance for unit-variance white noise at the input.
% Delay: group delay at low frequency, i.e. how far the output lags a ramp.
noise_gain = zeros(n_filters, 1);
delay_s = zeros(n_filters, 1);
for k = 1:n_filters
    b = filters{k, 2};
    a = filters{k, 3};
    impulse = filter(b, a, [1; zeros(4999, 1)]);
    noise_gain(k) = sum(impulse .^ 2);
    delay_s(k) = sum((0:4999)' .* impulse) / sum(impulse) / fs;
end

fprintf('\n%-28s %12s %14s %12s %12s\n', 'filter', 'fc -3dB (Hz)', 'noise std (x)', 'delay (s)', 't90 (s)');
for k = 1:n_filters
    name = strrep(filters{k, 1}, '\alpha', 'alpha');
    fprintf('%-28s %12.4f %14.3f %12.1f %12.0f\n', name, cutoff_hz(k), ...
        sqrt(noise_gain(k)), delay_s(k), rise_90_s(k));
end
fprintf('\n"noise std (x)": remaining fraction of the noise standard deviation.\n');
