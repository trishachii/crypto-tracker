param(
    [Parameter(Mandatory=$true)]
    [string]$DocxPath,
    [string]$PdfPath = ""
)

$ErrorActionPreference = "Stop"
$Word = New-Object -ComObject Word.Application
$Word.Visible = $false
try {
    $fullDocx = (Resolve-Path -LiteralPath $DocxPath).Path
    $Doc = $Word.Documents.Open($fullDocx)
    # wdStatisticPages = 2
    $Pages = $Doc.ComputeStatistics(2)
    Write-Host "DOCX_PAGES:$Pages"
    if ($PdfPath -ne "") {
        $fullPdf = [System.IO.Path]::GetFullPath($PdfPath)
        # wdFormatPDF = 17
        $Doc.ExportAsFixedFormat($fullPdf, 17)
        Write-Host "PDF_GENERATED:$fullPdf"
    }
    $Doc.Close([ref]$false)
} finally {
    $Word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($Word) | Out-Null
    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()
}
