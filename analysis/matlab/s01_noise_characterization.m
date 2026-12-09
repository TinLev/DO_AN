%% s01 - Noise characterisation of the CO2 measurement
% Separates the measured CO2 into a slow trend (the room) and a residual
% (the sensor noise), then describes the residual: spread, distribution,
% correlation in time and spectrum. The two variances found here are the
% Q and R of the Kalman filter and are saved for the following scripts.
%
% Input:  newest data/interim/*_1s.csv (or set `source_file` below).
% Output: figures/s01_*.png and noise_params.mat.

clear; close all;
addpath(fullfile(fileparts(mfilename('fullpath')), 'lib'));
style = aqm_style();

source_file = '';          % '' = newest table in data/interim
fs = 1;                    % Hz
trend_window = 61;         % s, centred moving average; odd

data = aqm_load_samples(source_file);
[x, t] = aqm_longest_run(data.t, data.co2, fs);
fprintf('source: %s\n', data.file);
fprintf('analysed run: %d samples (%.1f h) from %s\n', numel(x), numel(x) / 3600, char(t(1)));

%% Trend and residual
trend = movmean(x, trend_window);
edge = (trend_window - 1) / 2;
keep = (edge + 1):(numel(x) - edge);          % the average is incomplete at the ends
residual = x(keep) - trend(keep);

% A centred mean of N samples of white noise leaves (1 - 1/N) of its
% variance in the residual, and puts 2*sigma^2/N^2 into the trend increments.
measurement_variance = var(residual) / (1 - 1 / trend_window);
sigma = sqrt(measurement_variance);
increment_variance = var(diff(trend(keep)));
process_variance = max(increment_variance - 2 * measurement_variance / trend_window ^ 2, 1e-4);

fprintf('noise standard deviation: %.2f ppm\n', sigma);
fprintf('measurement variance R:   %.2f ppm^2\n', measurement_variance);
fprintf('process variance Q:       %.4f ppm^2 per step\n', process_variance);

%% Figure 1 - signal, trend and residual
fig = figure('Position', [100 100 900 600]);
subplot(2, 1, 1);
plot(t, x, 'Color', style.series(1, :), 'LineWidth', 0.8); hold on;
plot(t, trend, 'Color', style.series(2, :));
title('CO2 đo được và xu hướng (ppm)');
legend('Giá trị đo', sprintf('Trung bình trượt %d s', trend_window), 'Location', 'best');
subplot(2, 1, 2);
plot(t(keep), residual, 'Color', style.series(1, :), 'LineWidth', 0.8);
title(sprintf('Phần dư (nhiễu), độ lệch chuẩn %.1f ppm', sigma));
aqm_savefig(fig, 's01_signal_trend_residual');

%% Figure 2 - distribution of the noise
fig = figure('Position', [100 100 700 420]);
histogram(residual, 'Normalization', 'pdf', 'FaceColor', style.series(1, :), ...
    'EdgeColor', style.surface);
hold on;
grid_ppm = linspace(min(residual), max(residual), 300);
normal_pdf = exp(-0.5 * (grid_ppm / std(residual)) .^ 2) / (std(residual) * sqrt(2 * pi));
plot(grid_ppm, normal_pdf, 'Color', style.series(2, :));
title('Phân bố của nhiễu so với phân bố chuẩn');
xlabel('ppm'); ylabel('Mật độ xác suất');
legend('Nhiễu đo được', 'Phân bố chuẩn cùng phương sai', 'Location', 'best');
aqm_savefig(fig, 's01_noise_distribution');

skewness_ = mean(residual .^ 3) / std(residual, 1) ^ 3;
kurtosis_ = mean(residual .^ 4) / std(residual, 1) ^ 4;
fprintf('skewness %.2f (0 for normal), kurtosis %.2f (3 for normal)\n', skewness_, kurtosis_);

%% Figure 3 - autocorrelation: is the noise white?
max_lag = 60;
centred = residual - mean(residual);
acf = zeros(max_lag + 1, 1);
for lag = 0:max_lag
    acf(lag + 1) = sum(centred(1:end - lag) .* centred(1 + lag:end)) / sum(centred .^ 2);
end
bound = 1.96 / sqrt(numel(centred));

fig = figure('Position', [100 100 700 420]);
stem(0:max_lag, acf, 'filled', 'Color', style.series(1, :), 'MarkerSize', 3); hold on;
plot([0 max_lag], [bound bound], '--', 'Color', style.ink, 'LineWidth', 1);
plot([0 max_lag], [-bound -bound], '--', 'Color', style.ink, 'LineWidth', 1);
title('Hàm tự tương quan của nhiễu');
xlabel('Độ trễ (s)');
legend('Tự tương quan', 'Khoảng tin cậy 95% của nhiễu trắng', 'Location', 'best');
aqm_savefig(fig, 's01_noise_autocorrelation');
fprintf('autocorrelation at lag 1: %.2f (white noise: within +/- %.3f)\n', acf(2), bound);

%% Figure 4 - spectrum of the noise
[pxx, f] = aqm_psd(residual, fs, 1024);
fig = figure('Position', [100 100 700 420]);
loglog(f(2:end), pxx(2:end), 'Color', style.series(1, :));
hold on;
loglog([f(2) f(end)], 2 * measurement_variance / fs * [1 1], '--', 'Color', style.ink, ...
    'LineWidth', 1);
title('Mật độ phổ công suất của nhiễu (ppm^2/Hz)');
xlabel('Tần số (Hz)');
legend('Nhiễu đo được', 'Nhiễu trắng cùng phương sai', 'Location', 'best');
aqm_savefig(fig, 's01_noise_spectrum');

%% Save for the following scripts
params_file = fullfile(fileparts(mfilename('fullpath')), 'noise_params.mat');
source = data.file;
save(params_file, 'measurement_variance', 'process_variance', 'sigma', 'source');
fprintf('saved: %s\n', params_file);
