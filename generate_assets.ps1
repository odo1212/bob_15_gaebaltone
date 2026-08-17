Add-Type -AssemblyName System.Drawing

$outDir = Join-Path $PSScriptRoot "assets\generated"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function New-Bitmap($w, $h) {
    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $bmp.MakeTransparent()
    return $bmp
}

function Save-Png($bmp, $name) {
    $path = Join-Path $outDir $name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
}

function New-Graphics($bmp) {
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    return $g
}

function Make-Head {
    $bmp = New-Bitmap 420 420
    $g = New-Graphics $bmp
    $orange = [System.Drawing.Color]::FromArgb(255, 247, 139, 28)
    $orange2 = [System.Drawing.Color]::FromArgb(255, 255, 173, 58)
    $leaf = [System.Drawing.Color]::FromArgb(255, 64, 156, 73)
    $outline = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 160, 72, 0)), 10
    $brush1 = New-Object System.Drawing.Drawing2D.LinearGradientBrush ([System.Drawing.Point]::new(0,0)), ([System.Drawing.Point]::new(420,420)), $orange2, $orange
    $g.FillEllipse($brush1, 40, 70, 340, 300)
    $g.DrawEllipse($outline, 40, 70, 340, 300)
    $g.FillEllipse((New-Object System.Drawing.SolidBrush $leaf), 190, 18, 34, 90)
    $points = [System.Drawing.Point[]]@(
        [System.Drawing.Point]::new(200, 58),
        [System.Drawing.Point]::new(255, 10),
        [System.Drawing.Point]::new(320, 40),
        [System.Drawing.Point]::new(245, 88)
    )
    $g.FillPolygon((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 86, 184, 92))), $points)
    $g.Dispose()
    Save-Png $bmp "head_shell.png"
}

function Make-Face($name, $mode) {
    $bmp = New-Bitmap 220 180
    $g = New-Graphics $bmp
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 64, 35, 18)), 8
    $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 64, 35, 18))
    $g.FillEllipse($brush, 40, 55, 22, 30)
    $g.FillEllipse($brush, 155, 55, 22, 30)
    if ($mode -eq "happy") {
        $g.DrawArc($pen, 60, 70, 100, 60, 10, 160)
    } else {
        $g.DrawLine($pen, 32, 42, 70, 54)
        $g.DrawLine($pen, 150, 54, 188, 42)
        $g.DrawArc($pen, 60, 85, 100, 40, 200, 140)
    }
    $g.Dispose()
    Save-Png $bmp $name
}

function Make-Torso {
    $bmp = New-Bitmap 320 420
    $g = New-Graphics $bmp
    $outline = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 160, 72, 0)), 8
    $bodyBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 150, 46))
    $white = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 249, 235))
    $slice = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 255, 188, 79)), 6
    $points = [System.Drawing.Point[]]@(
        [System.Drawing.Point]::new(65, 40),
        [System.Drawing.Point]::new(255, 40),
        [System.Drawing.Point]::new(285, 360),
        [System.Drawing.Point]::new(35, 360)
    )
    $g.FillPolygon($bodyBrush, $points)
    $g.DrawPolygon($outline, $points)
    $g.FillEllipse($white, 95, 132, 130, 130)
    $g.DrawEllipse($outline, 95, 132, 130, 130)
    for ($i = 0; $i -lt 6; $i++) {
        $angle = $i * 60
        $rad = [Math]::PI * $angle / 180.0
        $x2 = 160 + [Math]::Cos($rad) * 52
        $y2 = 197 + [Math]::Sin($rad) * 52
        $g.DrawLine($slice, 160, 197, $x2, $y2)
    }
    $g.Dispose()
    Save-Png $bmp "torso.png"
}

function Make-Limb($name, $flip) {
    $bmp = New-Bitmap 180 420
    $g = New-Graphics $bmp
    $outline = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 160, 72, 0)), 7
    $bodyBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 154, 48))
    $gloveBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 250, 248, 240))
    $bootBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 250, 248, 240))
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $points = [System.Drawing.Point[]]@(
        [System.Drawing.Point]::new(78, 25),
        [System.Drawing.Point]::new(120, 85),
        [System.Drawing.Point]::new(113, 285),
        [System.Drawing.Point]::new(72, 392),
        [System.Drawing.Point]::new(42, 382),
        [System.Drawing.Point]::new(58, 273),
        [System.Drawing.Point]::new(60, 84)
    )
    $path.AddClosedCurve($points)
    if ($flip) {
        $matrix = New-Object System.Drawing.Drawing2D.Matrix
        $matrix.Scale(-1, 1)
        $matrix.Translate(-180, 0, [System.Drawing.Drawing2D.MatrixOrder]::Append)
        $path.Transform($matrix)
    }
    $g.FillPath($bodyBrush, $path)
    $g.DrawPath($outline, $path)
    if ($name -like "*arm*") {
        $g.FillEllipse($gloveBrush, 42, 348, 72, 48)
        $g.DrawEllipse($outline, 42, 348, 72, 48)
    } else {
        $g.FillRectangle($bootBrush, 35, 340, 92, 58)
        $g.DrawRectangle($outline, 35, 340, 92, 58)
    }
    $g.Dispose()
    Save-Png $bmp $name
}

function Make-Cape {
    $bmp = New-Bitmap 420 430
    $g = New-Graphics $bmp
    $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(205, 189, 36, 31))
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 120, 20, 18)), 8
    $points = [System.Drawing.Point[]]@(
        [System.Drawing.Point]::new(150, 40),
        [System.Drawing.Point]::new(270, 40),
        [System.Drawing.Point]::new(380, 390),
        [System.Drawing.Point]::new(210, 330),
        [System.Drawing.Point]::new(40, 390)
    )
    $g.FillPolygon($brush, $points)
    $g.DrawPolygon($pen, $points)
    $g.Dispose()
    Save-Png $bmp "cape.png"
}

function Make-Star {
    $bmp = New-Bitmap 220 220
    $g = New-Graphics $bmp
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 255, 211, 61)), 7
    $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(220, 255, 231, 105))
    $pts = [System.Drawing.PointF[]]@()
    for ($i = 0; $i -lt 10; $i++) {
        $radius = if ($i % 2 -eq 0) { 90 } else { 40 }
        $angle = (-90 + ($i * 36)) * [Math]::PI / 180
        $pts += [System.Drawing.PointF]::new(110 + [Math]::Cos($angle) * $radius, 110 + [Math]::Sin($angle) * $radius)
    }
    $g.FillPolygon($brush, $pts)
    $g.DrawPolygon($pen, $pts)
    $g.Dispose()
    Save-Png $bmp "action_star.png"
}

Make-Head
Make-Face "face_happy.png" "happy"
Make-Face "face_power.png" "power"
Make-Torso
Make-Limb "left_arm.png" $false
Make-Limb "right_arm.png" $true
Make-Limb "left_leg.png" $false
Make-Limb "right_leg.png" $true
Make-Cape
Make-Star
