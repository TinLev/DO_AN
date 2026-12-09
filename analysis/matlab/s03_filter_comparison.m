%% s03 - Comparison of the filters on a known signal and on measured data
% Part A uses a synthetic signal whose true value is known, so the error of
% every filter can be measured exactly: a slow room-like rise, a sudden
% step, and impulses, with noise of the variance measured in s01.
% Part B applies the same filters to the measured CO2. The truth is not
% known there, so the reference is a non-causal (centred) average, which a
% real-time filter cannot use but which shows how far each one lags.
%
% Output: figures/s03_*.png and results/filter_comparison.csv.

clear; close all;
addpath(fullfile(fileparts(mfilename('fullpath')), 'lib'));
style = aqm_style();
design = aqm_design();
fs = design.fs;
rng(7);

fir_b = aqm_fir_lowpass(design.fir_length, design.fir_cutoff_hz, fs);
ema_a = [1, -(1 - design.ema_alpha)];
med = @(x) movmedian(x, [design.median_window - 1, 0]);    % trailing window: causal

filters = {
    'Không lọc',              @(x) x
    'Trung vị',               med
    'Trung bình trượt',       @(x) aqm_causal(ones(1, design.ma_length) / design.ma_length, 1, x)
    'FIR thông thấp',         @(x) aqm_causal(fir_b, 1, x)
    'IIR bậc 1',              @(x) aqm_causal(design.ema_alpha, ema_a, x)
    'Kalman',                 @(x) aqm_kalman(x, design.kalman_q, design.kalman_r)
    'Trung vị + IIR bậc 1',   @(x) aqm_causal(design.ema_alpha, ema_a, med(x))
    'Giới hạn tốc độ + Kalman', @(x) aqm_kalman(aqm_slew_limit(x, design.slew_rise, design.slew_fall), design.kalman_q, design.kalman_r)
};
n_filters = size(filters, 1);

%% Part A - synthetic signal with known truth
n = 3600;
time_s = (0:n - 1)';
truth = 600 + 900 * (1 - exp(-time_s / 1500));            % room filling up
truth(time_s >= 2400) = truth(time_s >= 2400) + 150;      % sudden change
sigma = sqrt(design.kalman_r);
measured = truth + sigma * randn(n, 1);
impulse_at = [500 1300 2000 3100];
measured(impulse_at) = measured(impulse_at) + 12 * sigma; % isolated outliers

settled = 200:n;                                           % ignore the start-up
after_step = 2400:2700;
rmse_a = zeros(n_filters, 1);
peak_error_a = zeros(n_filters, 1);
settle_s = zeros(n_filters, 1);
outputs_a = zeros(n, n_filters);
for k = 1:n_filters
    y = filters{k, 2}(measured);
    outputs_a(:, k) = y;
    error_ = y - truth;
    rmse_a(k) = sqrt(mean(error_(settled) .^ 2));
    peak_error_a(k) = max(abs(error_(impulse_at(2):impulse_at(2) + 30)));
    % Time for the output to cover 90 % of the 150 ppm step.
    covered = find(y(after_step) - truth(2399) >= 0.9 * 150, 1);
    if isempty(covered)
        settle_s(k) = NaN;
    else
        settle_s(k) = (covered - 1) / fs;
    end
end

fig = figure('Position', [100 100 950 620]);
shown = [1 3 6 7];
subplot(2, 1, 1);
plot(time_s, measured, 'Color', [style.series(1, :) 0.35], 'LineWidth', 0.6); hold on;
for k = shown(2:end)
    plot(time_s, outputs_a(:, k), 'Color', style.series(find(shown == k), :));
end
plot(time_s, truth, 'k--', 'LineWidth', 1);
title('Tín hiệu thử có giá trị thật đã biết (ppm)');
legend([{'Giá trị đo'}; filters(shown(2:end), 1); {'Giá trị thật'}], 'Location', 'southeast');
subplot(2, 1, 2);
window = 2350:2600;
plot(time_s(window), measured(window), 'Color', [style.series(1, :) 0.35], 'LineWidth', 0.6);
hold on;
for k = shown(2:end)
    plot(time_s(window), outputs_a(window, k), 'Color', style.series(find(shown == k), :));
end
plot(time_s(window), truth(window), 'k--', 'LineWidth', 1);
title('Phóng to quanh bước nhảy 150 ppm');
xlabel('Thời gian (s)');
aqm_savefig(fig, 's03_synthetic_comparison');

%% Part B - measured data
data = aqm_load_samples('');
[x, t] = aqm_longest_run(data.t, data.co2, fs);
reference_window = 121;
reference = movmean(x, reference_window);
edge = (reference_window - 1) / 2 + 200;
if numel(x) < 2 * edge + 600
    error('aqm:shortRun', ['The longest uninterrupted run has only %d samples; ', ...
        'at least %d are needed for part B.'], numel(x), 2 * edge + 600);
end
valid = (edge + 1):(numel(x) - edge);

rmse_b = zeros(n_filters, 1);
lag_b = zeros(n_filters, 1);
roughness_b = zeros(n_filters, 1);
outputs_b = zeros(numel(x), n_filters);
for k = 1:n_filters
    y = filters{k, 2}(x);
    outputs_b(:, k) = y;
    rmse_b(k) = sqrt(mean((y(valid) - reference(valid)) .^ 2));
    roughness_b(k) = std(diff(y(valid)));
    % Lag: the shift of the reference that best matches the output.
    best = Inf;
    for shift = 0:60
        mismatch = mean((y(valid) - reference(valid - shift)) .^ 2);
        if mismatch < best
            best = mismatch;
            lag_b(k) = shift / fs;
        end
    end
end

fig = figure('Position', [100 100 950 420]);
plot(t, x, 'Color', [style.series(1, :) 0.35], 'LineWidth', 0.6); hold on;
for k = shown(2:end)
    plot(t, outputs_b(:, k), 'Color', style.series(find(shown == k), :));
end
title('Số liệu đo thật sau từng bộ lọc (ppm)');
legend([{'Giá trị đo'}; filters(shown(2:end), 1)], 'Location', 'best');
aqm_savefig(fig, 's03_measured_comparison');

%% Table
results = table(filters(:, 1), rmse_a, peak_error_a, settle_s, rmse_b, lag_b, roughness_b, ...
    'VariableNames', {'filter', 'rmse_true_ppm', 'peak_error_after_impulse_ppm', ...
    'step_90_s', 'rmse_vs_reference_ppm', 'lag_s', 'roughness_ppm'});
disp(results);

results_folder = fullfile(fileparts(mfilename('fullpath')), 'results');
if ~exist(results_folder, 'dir')
    mkdir(results_folder);
end
results_file = fullfile(results_folder, 'filter_comparison.csv');
writetable(results, results_file);
fprintf('table: %s\n', results_file);
fprintf('measured data: %s\n', data.file);
