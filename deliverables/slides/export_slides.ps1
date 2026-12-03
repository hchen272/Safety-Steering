param(
    [string]$PptxPath = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($PptxPath)) {
    $PptxPath = Join-Path $root "Project4_Activation_Steering_Slides.pptx"
}
$pptxPath = [System.IO.Path]::GetFullPath($PptxPath)
$pdfPath = [System.IO.Path]::ChangeExtension($pptxPath, ".pdf")
if (-not (Test-Path -LiteralPath $pptxPath)) {
    throw "Missing slide deck: $pptxPath"
}

$powerPoint = $null
$presentation = $null
try {
    $powerPoint = New-Object -ComObject PowerPoint.Application
    $powerPoint.Visible = [int]-1
    $presentation = $powerPoint.Presentations.Open($pptxPath, $false, $false, $false)
    $presentation.SaveAs($pdfPath, 32)
    Write-Output "PASS: $pdfPath"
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
