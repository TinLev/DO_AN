function root = aqm_repo_root()
%AQM_REPO_ROOT Absolute path of the repository (this file is in analysis/matlab/lib).
    root = fileparts(fileparts(fileparts(fileparts(mfilename('fullpath')))));
end
