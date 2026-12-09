%% s04 - Export the designed coefficients to the firmware
% Writes firmware/lib/signal_processing/filter_coefficients.h from the
% design in lib/aqm_design.m, so that coefficients are never copied by hand,
% and prints the scalar parameters to put in firmware/include/app_config.h.

clear; close all;
addpath(fullfile(fileparts(mfilename('fullpath')), 'lib'));
design = aqm_design();

taps = aqm_fir_lowpass(design.pm_fir_length, design.pm_fir_cutoff_hz, design.fs);

header_file = fullfile(aqm_repo_root(), 'firmware', 'lib', 'signal_processing', ...
    'filter_coefficients.h');

lines = {
    '#pragma once'
    ''
    '#include <stddef.h>'
    ''
    '// GENERATED FILE - do not edit. Regenerate with'
    '// analysis/matlab/s04_export_coefficients.m'
    '//'
    sprintf('// Generated: %s', char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm')))
    sprintf('// FIR low-pass for PM2.5: %d taps, Hamming window, cut-off %.4g Hz at %g Hz sampling.', ...
        design.pm_fir_length, design.pm_fir_cutoff_hz, design.fs)
    'namespace coeffs {'
    ''
    sprintf('constexpr size_t kPmFirLength = %d;', design.pm_fir_length)
    'const float kPmFirTaps[kPmFirLength] = {'
};
for k = 1:numel(taps)
    lines{end + 1, 1} = sprintf('    %.9ef,', taps(k)); %#ok<SAGROW>
end
lines = [lines; {'};'; ''; '}  // namespace coeffs'}];

fid = fopen(header_file, 'w');
if fid < 0
    error('aqm:write', 'Cannot write %s', header_file);
end
fprintf(fid, '%s\n', lines{:});
fclose(fid);
fprintf('written: %s\n', header_file);
fprintf('sum of taps: %.6f (must be 1)\n', sum(taps));

%% Scalar parameters for app_config.h
q = design.kalman_q;
r = design.kalman_r;
p_prior = (q + sqrt(q ^ 2 + 4 * q * r)) / 2;
fprintf('\nCopy into firmware/include/app_config.h:\n');
fprintf('  kCo2ProcessVariance     = %.4ff\n', q);
fprintf('  kCo2MeasurementVariance = %.2ff\n', r);
fprintf('  kPm25LowPassAlpha       = %.2ff\n', design.ema_alpha);
fprintf('Steady-state Kalman gain with these variances: %.4f\n', p_prior / (p_prior + r));
