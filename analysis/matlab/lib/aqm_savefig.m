function path = aqm_savefig(fig, name)
%AQM_SAVEFIG Save a figure as PNG in analysis/matlab/figures.

    folder = fullfile(fileparts(fileparts(mfilename('fullpath'))), 'figures');
    if ~exist(folder, 'dir')
        mkdir(folder);
    end
    path = fullfile(folder, [name '.png']);
    try
        exportgraphics(fig, path, 'Resolution', 200);
    catch
        print(fig, path, '-dpng', '-r200');   % MATLAB older than R2020a
    end
    fprintf('figure: %s\n', path);
end
