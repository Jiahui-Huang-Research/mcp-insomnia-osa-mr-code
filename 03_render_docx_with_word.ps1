param(
    [Parameter(Mandatory = $true)]
    [string[]]$InputDocx,

    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null

$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0

    foreach ($inputPath in $InputDocx) {
        $resolved = (Resolve-Path -LiteralPath $inputPath).Path
        $stem = [System.IO.Path]::GetFileNameWithoutExtension($resolved)
        $docOut = Join-Path $OutputDirectory $stem
        New-Item -ItemType Directory -Path $docOut -Force | Out-Null
        $pdfPath = Join-Path $docOut ($stem + '.pdf')

        Write-Output "WORD_EXPORT_START`t$resolved"
        $doc = $word.Documents.Open($resolved, $false, $true)
        try {
            $doc.ExportAsFixedFormat($pdfPath, 17, $false, 0, 0, 1, $doc.ComputeStatistics(2), 0, $true, $true, 1, $true, $true, $false)
        }
        finally {
            $doc.Close($false)
            [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc)
        }
        Write-Output "WORD_EXPORT_DONE`t$pdfPath"
    }
}
finally {
    if ($null -ne $word) {
        $word.Quit()
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
