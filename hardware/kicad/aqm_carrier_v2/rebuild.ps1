# Rebuilds the carrier board from the schematic and tools\params.py:
#   footprints -> ERC -> netlist check -> routing -> legends -> mechanical check -> DRC ->
#   board netlist check -> manufacturing files, PDFs, BOM, STEP, 3D PNGs,
#   report figures, measurement sheet.
# Stops at the first check that fails. Design rules are never changed here.
#
#   powershell -ExecutionPolicy Bypass -File rebuild.ps1            (full run, re-routes the board)
#   powershell -ExecutionPolicy Bypass -File rebuild.ps1 -SkipRoute (keep the tracks that are there)
#
# Close KiCad first: the scripts rewrite the .kicad_pcb file.
param([switch]$SkipRoute)

$root = $PSScriptRoot
$name = 'aqm_carrier_v2'
$sch = "$root\$name.kicad_sch"
$pcb = "$root\$name.kicad_pcb"
$out = "$root\output"
$tools = "$root\tools"
$cli = 'D:\KiCad\bin\kicad-cli.exe'
$py = 'D:\KiCad\bin\python.exe'
$figures = (Resolve-Path "$root\..\..\..\thesis\figures").Path
$report = New-Object System.Collections.Generic.List[string]

function Step([string]$text) { Write-Host "== $text" -ForegroundColor Cyan }
function Note([string]$text) { Write-Host "   $text"; $script:report.Add($text) }
function Fail([string]$text) {
    Write-Host "REBUILD FAILED: $text" -ForegroundColor Red
    $script:report.Add("FAILED: $text")
    $script:report | Set-Content -Path "$out\build_report.txt" -Encoding utf8
    exit 1
}

if (Get-Process | Where-Object { $_.ProcessName -match '^(kicad|eeschema|pcbnew)$' }) {
    Write-Host 'KiCad is running. Close it and run this script again.' -ForegroundColor Red
    exit 1
}
if (Test-Path 'D:\LVT_HTT_build\tmp') { $env:TEMP = 'D:\LVT_HTT_build\tmp'; $env:TMP = $env:TEMP }
New-Item -ItemType Directory -Force $out, "$out\gerber", "$out\pcb_pdf" | Out-Null
$report.Add("aqm_carrier_v2 rebuild $(Get-Date -Format 'yyyy-MM-dd HH:mm')")

Step 'Parameters'
$stage = & $py -c "import sys; sys.path.insert(0, r'$tools'); import params; s = params.all_statuses(); print(params.BOARD_STAGE + '|' + str(sum(1 for x in s if x == params.DOAN)) + '|' + str(len(s)))" 2>$null
$parts = "$stage".Split('|')
Note "board stage: $($parts[0]); assumptions not measured: $($parts[1]) of $($parts[2])"

Step 'Footprints from params.py'
& $py "$tools\make_footprints.py" | Out-Null
if ($LASTEXITCODE -ne 0) { Fail 'make_footprints.py' }

Step 'Footprints on the board (update from library)'
$upd = & $py "$tools\update_footprints.py" $pcb 2>$null
$code = $LASTEXITCODE
$upd | Where-Object { $_ -match 'replaced|updated|DIFFERS' } | ForEach-Object { Note "footprints: $_" }
if ($code -ne 0) { Fail 'update_footprints.py could not update the board. Open the board in KiCad, run Tools > Update Footprints from Library for A1 and U1, save, close KiCad and run rebuild.ps1 again.' }
$replaced = @($upd | Where-Object { $_ -match 'replaced with the library version' }).Count
$chk = & $py "$tools\update_footprints.py" $pcb --check 2>$null
if ($LASTEXITCODE -ne 0) { Fail 'the footprints on the board still differ from the library generated from params.py; nothing was exported. Update them in KiCad (Tools > Update Footprints from Library) and run rebuild.ps1 again.' }
Note "footprints on the board match the library ($replaced replaced in this run)"
if ($replaced -gt 0 -and $SkipRoute) { Fail 'footprints changed, so the board has to be routed again: run rebuild.ps1 without -SkipRoute' }

Step 'ERC'
& $cli sch erc --severity-all --format json -o "$out\erc.json" $sch | Out-Null
$erc = Get-Content "$out\erc.json" -Raw | ConvertFrom-Json
$ercCount = 0
foreach ($sheet in $erc.sheets) { $ercCount += @($sheet.violations).Count }
Note "ERC violations: $ercCount"
if ($ercCount -ne 0) { Fail 'ERC has violations (see output\erc.json)' }

Step 'Netlist of the schematic against the wiring table'
& $cli sch export netlist --format kicadsexpr -o "$out\$name.net" $sch | Out-Null
$net = & $py "$tools\check_netlist.py" "$out\$name.net" 2>$null
$net | ForEach-Object { Note "schematic: $_" }
if ($LASTEXITCODE -ne 0) { Fail 'schematic netlist differs from the wiring table / params.py' }

if (-not $SkipRoute) {
    Step 'Routing (a few minutes)'
    $route = & $py "$tools\route_board.py" $pcb 2>$null
    $code = $LASTEXITCODE
    $route | Where-Object { $_ -match '^tracks|^stitching|saved|FAILED|NOT SAVED' } | Select-Object -Last 3 | ForEach-Object { Note "routing: $_" }
    if ($code -ne 0) { Fail 'route_board.py could not route every net' }
}

Step 'Silkscreen legends'
$silk = & $py "$tools\silk_labels.py" $pcb 2>$null
if ($LASTEXITCODE -ne 0) { Fail 'silk_labels.py' }
Note "legends: $($silk | Select-Object -Last 1)"

Step 'Mechanical check (display on J6, USB plug)'
$mech = & $py "$tools\check_mechanical.py" $pcb 2>$null
$code = $LASTEXITCODE
$mech | ForEach-Object { Note "mechanical: $_" }
if ($code -ne 0) { Fail 'the display or the USB plug would hit a tall part (see the lines above); move the parts in KiCad and run rebuild.ps1 again' }
Step 'DRC (all severities, schematic parity, zones refilled and saved)'
& $cli pcb drc --severity-all --schematic-parity --refill-zones --save-board --format json -o "$out\drc_final.json" $pcb | Out-Null
$drc = Get-Content "$out\drc_final.json" -Raw | ConvertFrom-Json
$v = @($drc.violations).Count; $u = @($drc.unconnected_items).Count; $s = @($drc.schematic_parity).Count
Note "DRC violations: $v, unconnected: $u, schematic parity issues: $s"
$pro = Get-Content "$root\$name.kicad_pro" -Raw | ConvertFrom-Json
$rules = $pro.board.design_settings.rules
Note "rules in force: clearance $($rules.min_clearance) mm, track $($rules.min_track_width) mm, exclusions $(@($pro.board.design_settings.drc_exclusions).Count)"
if ($v + $u + $s -ne 0) { Fail 'DRC is not clean (see output\drc_final.json)' }

Step 'Netlist of the board against the wiring table'
$net = & $py "$tools\check_netlist.py" --board $pcb 2>$null
$code = $LASTEXITCODE
$net | Where-Object { $_ -match 'nets|NETLIST|MISMATCH|differs' } | ForEach-Object { Note "board: $_" }
if ($code -ne 0) { Fail 'board netlist differs from the wiring table / params.py' }

Step 'Gerber + drill'
Get-ChildItem "$out\gerber" -File | Remove-Item
& $cli pcb export gerbers -o "$out\gerber" --layers 'F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts' --subtract-soldermask $pcb | Out-Null
if ($LASTEXITCODE -ne 0) { Fail 'gerber export' }
& $cli pcb export drill -o "$out\gerber" --format excellon --excellon-units mm --excellon-zeros-format decimal --excellon-oval-format alternate --excellon-separate-th $pcb | Out-Null
if ($LASTEXITCODE -ne 0) { Fail 'drill export' }
$zip = "$out\${name}_gerber_jlcpcb.zip"
if (Test-Path $zip) { Remove-Item $zip }
$fab = Get-ChildItem "$out\gerber" -File | Where-Object Extension -ne '.gbrjob'
Compress-Archive -Path $fab.FullName -DestinationPath $zip
Note "gerber zip: $($fab.Count) files"
if ($fab.Count -ne 9) { Fail "expected 7 gerbers + 2 drill files, found $($fab.Count)" }

Step 'PDF, BOM, STEP, 3D PNG'
& $cli sch export pdf -o "$out\${name}_schematic.pdf" $sch | Out-Null
if ($LASTEXITCODE -ne 0) { Fail 'schematic PDF' }
Get-ChildItem "$out\pcb_pdf" -File | Remove-Item
& $cli pcb export pdf -o "$out\pcb_pdf" --layers 'F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,F.Fab' --common-layers 'Edge.Cuts' --mode-separate $pcb | Out-Null
if ($LASTEXITCODE -ne 0) { Fail 'board PDF' }
& $cli sch export bom -o "$out\${name}_bom.csv" --fields 'Reference,Value,Footprint,${QUANTITY}' --labels 'Reference,Value,Footprint,Qty' --group-by 'Value,Footprint' $sch | Out-Null
if ($LASTEXITCODE -ne 0) { Fail 'BOM' }
& $cli pcb export step -o "$out\$name.step" --force --subst-models $pcb | Out-Null
if (-not (Test-Path "$out\$name.step")) { Fail 'STEP' }
& $cli pcb render --side top --width 2000 --height 1600 -o "$out\${name}_3d_top.png" $pcb | Out-Null
& $cli pcb render --side bottom --width 2000 --height 1600 -o "$out\${name}_3d_bottom.png" $pcb | Out-Null
if (-not (Test-Path "$out\${name}_3d_bottom.png")) { Fail '3D render' }

Step 'Assembly drawing and placement list'
& $cli pcb export pdf -o "$out\${name}_assembly.pdf" --layers 'F.Fab,F.SilkS,Dwgs.User,Edge.Cuts' --mode-single --black-and-white $pcb | Out-Null
if (-not (Test-Path "$out\${name}_assembly.pdf")) { Fail 'assembly PDF' }
& $cli pcb export pos -o "$out\${name}_placement.csv" --format csv --units mm --side front $pcb | Out-Null
if (-not (Test-Path "$out\${name}_placement.csv")) { Fail 'placement list' }

Step 'Figures for the report'
$tmp = "$out\_svg"
New-Item -ItemType Directory -Force $tmp | Out-Null
& $cli sch export svg -o $tmp --exclude-drawing-sheet --no-background-color $sch | Out-Null
Copy-Item "$tmp\$name.svg" "$figures\hinh_2_3_so_do_nguyen_ly.svg" -Force
& $cli pcb export svg -o "$figures\hinh_2_5_mach_in_lop_dong_tren.svg" --layers 'F.Cu,Edge.Cuts' --mode-single --exclude-drawing-sheet --page-size-mode 2 --black-and-white $pcb | Out-Null
& $cli pcb export svg -o "$figures\hinh_2_6_mach_in_lop_dong_duoi.svg" --layers 'B.Cu,Edge.Cuts' --mode-single --exclude-drawing-sheet --page-size-mode 2 --black-and-white --mirror $pcb | Out-Null
& $cli pcb export svg -o "$figures\hinh_2_7_mach_in_bo_tri.svg" --layers 'F.SilkS,F.Fab,Edge.Cuts' --mode-single --exclude-drawing-sheet --page-size-mode 2 --black-and-white $pcb | Out-Null
Copy-Item "$out\${name}_3d_top.png" "$figures\hinh_2_4_mach_in_3d_mat_tren.png" -Force
Copy-Item "$out\${name}_3d_bottom.png" "$figures\hinh_2_4_mach_in_3d_mat_duoi.png" -Force
# SVG -> PNG with the Edge that ships with Windows (headless screenshot of a
# page that shows the SVG at 3000 px width); nothing has to be installed.
$edge = @('C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', 'C:\Program Files\Microsoft\Edge\Application\msedge.exe') | Where-Object { Test-Path $_ } | Select-Object -First 1
$scratch = if ($env:TEMP) { $env:TEMP } else { $out }
foreach ($f in 'hinh_2_3_so_do_nguyen_ly', 'hinh_2_5_mach_in_lop_dong_tren', 'hinh_2_6_mach_in_lop_dong_duoi', 'hinh_2_7_mach_in_bo_tri') {
    $svg = "$figures\$f.svg"
    $png = "$figures\$f.png"
    if (Test-Path $png) { Remove-Item $png }
    if (-not $edge) { Note "no Edge found: $f stays SVG only"; continue }
    $head = (Get-Content $svg -TotalCount 15) -join ' '
    if ($head -notmatch 'width="([\d.]+)mm"\s+height="([\d.]+)mm"') { Fail "cannot read the size of $f.svg" }
    $w = 3000
    $h = [int]($w * [double]$Matches[2] / [double]$Matches[1])
    $page = "$scratch\aqm_figure.html"
    Set-Content $page "<html><body style='margin:0;background:#fff;overflow:hidden'><img src='$(([Uri]$svg).AbsoluteUri)' style='width:${w}px;height:${h}px;display:block'></body></html>" -Encoding utf8
    Start-Process -FilePath $edge -ArgumentList '--headless', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', "--user-data-dir=$scratch\edge_profile", "--window-size=$w,$h", "--screenshot=$png", ([Uri]$page).AbsoluteUri -Wait
    if (-not (Test-Path $png)) { Fail "figure $f.png" }
}
Remove-Item $tmp -Recurse -Force
Note "figures written to $figures"

Step 'High-resolution review images (output\review)'
$review = "$out\review"
New-Item -ItemType Directory -Force $review | Out-Null
Get-ChildItem $review -File | Remove-Item
& $cli pcb export svg -o "$review\front_copper_silk.svg" --layers 'F.Cu,F.Mask,F.SilkS,Edge.Cuts' --mode-single --exclude-drawing-sheet --page-size-mode 2 $pcb | Out-Null
& $cli pcb export svg -o "$review\back_copper.svg" --layers 'B.Cu,B.Mask,B.SilkS,Edge.Cuts' --mode-single --exclude-drawing-sheet --page-size-mode 2 --mirror $pcb | Out-Null
& $cli pcb export svg -o "$review\front_silk_pads.svg" --layers 'F.SilkS,F.Mask,Edge.Cuts' --mode-single --exclude-drawing-sheet --page-size-mode 2 --black-and-white $pcb | Out-Null
if ($edge) {
    foreach ($f in 'front_copper_silk', 'back_copper', 'front_silk_pads') {
        $page = "$scratch\aqm_figure.html"
        Set-Content $page "<html><body style='margin:0;background:#fff;overflow:hidden'><img src='$(([Uri]"$review\$f.svg").AbsoluteUri)' style='width:5000px;height:4000px;display:block'></body></html>" -Encoding utf8
        Start-Process -FilePath $edge -ArgumentList '--headless', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', "--user-data-dir=$scratch\edge_profile", '--window-size=5000,4000', "--screenshot=$review\$f.png", ([Uri]$page).AbsoluteUri -Wait
    }
}
& $cli pcb render --side top --width 4000 --height 3200 -o "$review\3d_top.png" $pcb | Out-Null
& $cli pcb render --side bottom --width 4000 --height 3200 -o "$review\3d_bottom.png" $pcb | Out-Null
Note "review images: $(@(Get-ChildItem $review -Filter *.png).Count) PNG"

Step 'Measurement sheet'
$sheet = & $py "$tools\make_measure_sheet.py" 2>$null
if ($LASTEXITCODE -ne 0) { Fail 'make_measure_sheet.py' }
Note "$sheet"

$report.Add('RESULT: ERC, netlist (schematic and board) and DRC passed; all files exported.')
$report | Set-Content -Path "$out\build_report.txt" -Encoding utf8
Write-Host 'REBUILD OK' -ForegroundColor Green
exit 0
