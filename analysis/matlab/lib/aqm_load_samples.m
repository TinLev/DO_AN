function data = aqm_load_samples(file)
%AQM_LOAD_SAMPLES Load a 1-second table written by aqm_forecast.plot_log.
%   data = AQM_LOAD_SAMPLES() loads the newest *_1s.csv in data/interim.
%   data = AQM_LOAD_SAMPLES(file) loads the given file.
%
%   Returns a struct with column vectors: t (datetime), co2, co2_filt, pm25,
%   temp, rh, and the source file name. Missing values are NaN.

    if nargin < 1 || isempty(file)
        folder = fullfile(aqm_repo_root(), 'data', 'interim');
        listing = dir(fullfile(folder, '*_1s.csv'));
        if isempty(listing)
            error('aqm:noData', ['No *_1s.csv in %s. Run ', ...
                '"python -m aqm_forecast.plot_log <log>" first.'], folder);
        end
        [~, newest] = max([listing.datenum]);
        file = fullfile(folder, listing(newest).name);
    end

    opts = detectImportOptions(file);
    opts = setvartype(opts, 'time', 'char');
    opts = setvartype(opts, 'co2_level', 'char');
    table_ = readtable(file, opts);

    % pandas writes fractional seconds only when the data has them.
    try
        t = datetime(table_.time, 'InputFormat', 'yyyy-MM-dd HH:mm:ss.SSSSSS');
    catch
        t = datetime(table_.time, 'InputFormat', 'yyyy-MM-dd HH:mm:ss');
    end

    data.file = file;
    data.t = t(:);
    data.co2 = table_.co2_raw(:);
    data.co2_filt = table_.co2_filt(:);
    data.pm25 = table_.pm25_raw(:);
    data.temp = table_.temp_c(:);
    data.rh = table_.rh_pct(:);
end
