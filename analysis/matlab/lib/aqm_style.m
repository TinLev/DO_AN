function style = aqm_style()
%AQM_STYLE Colours and defaults shared by all figures (same palette as the
%   Python figures, so the report looks uniform).

    style.series = [ 42 120 214;      % blue
                    235 104  52;      % orange
                     27 175 122;      % aqua
                    237 161   0;      % yellow
                    232 123 164;      % magenta
                     98  80 214] / 255;   % violet
    style.surface = [252 252 251] / 255;
    style.ink = [82 81 78] / 255;
    style.grid = [225 224 217] / 255;

    set(groot, 'defaultFigureColor', style.surface);
    set(groot, 'defaultAxesColor', style.surface);
    set(groot, 'defaultAxesColorOrder', style.series);
    set(groot, 'defaultAxesFontSize', 10);
    set(groot, 'defaultAxesBox', 'off');
    set(groot, 'defaultAxesYGrid', 'on');
    set(groot, 'defaultAxesGridColor', style.grid);
    set(groot, 'defaultAxesGridAlpha', 1);
    set(groot, 'defaultAxesXColor', style.ink);
    set(groot, 'defaultAxesYColor', style.ink);
    set(groot, 'defaultLineLineWidth', 1.6);
    set(groot, 'defaultLegendBox', 'off');
end
