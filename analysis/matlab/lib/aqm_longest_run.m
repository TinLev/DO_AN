function [x, t] = aqm_longest_run(t, x, fs)
%AQM_LONGEST_RUN Longest stretch of evenly sampled, non-missing data.
%   The spectral and filter analyses assume a uniform sample rate, so they
%   are run on the longest run in which no value is NaN and consecutive
%   samples are one period apart (within 50 %).

    x = x(:);
    t = t(:);
    valid = ~isnan(x);
    step = [1 / fs; seconds(diff(t))];
    irregular = abs(step - 1 / fs) >= 0.5 / fs;

    best_start = 1;
    best_length = 0;
    run_start = 0;
    for k = 1:numel(x)
        if ~valid(k)
            run_start = 0;
            continue;
        end
        if run_start == 0 || irregular(k)
            run_start = k;
        end
        if k - run_start + 1 > best_length
            best_length = k - run_start + 1;
            best_start = run_start;
        end
    end

    index = best_start:(best_start + best_length - 1);
    x = x(index);
    t = t(index);
end
