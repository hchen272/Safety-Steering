param(
    [string]$PptxPath = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($PptxPath)) {
    $PptxPath = Join-Path $root "Project4_Activation_Steering_Poster.pptx"
}
$pptxPath = [System.IO.Path]::GetFullPath($PptxPath)
$pdfPath = [System.IO.Path]::ChangeExtension($pptxPath, ".pdf")
$pngPath = [System.IO.Path]::ChangeExtension($pptxPath, ".png")
if (-not (Test-Path -LiteralPath $pptxPath)) {
    throw "Missing poster: $pptxPath"
}

$powerPoint = $null
$presentation = $null
try {
    $powerPoint = New-Object -ComObject PowerPoint.Application
    $powerPoint.Visible = [int]-1
    $presentation = $powerPoint.Presentations.Open($pptxPath, $false, $false, $false)
    $presentation.Save()
    $presentation.SaveAs($pdfPath, 32)
    $presentation.Slides.Item(1).Export($pngPath, "PNG", 3000, 3750)
    Write-Output "PASS: $pdfPath"
    Write-Output "PASS: $pngPath"
}
finally {
    if ($null -ne $presentation) {
        $presentation.Close()
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($presentation)
    }
    if ($null -ne $powerPoint) {
        $powerPoint.Quit()
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($powerPoint)
    }
}
