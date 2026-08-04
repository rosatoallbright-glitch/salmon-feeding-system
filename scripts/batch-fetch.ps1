# 批量 fetch-url：5 个盲区知识模块
# 用法: pwsh scripts/batch-fetch.ps1

$ErrorActionPreference = "Continue"
$BASE = "http://localhost:8000"

Write-Host "1. Login..." -ForegroundColor Cyan
$login = Invoke-RestMethod -Uri "$BASE/api/auth/login" -Method Post -Body '{"username":"admin","password":"admin123"}' -ContentType "application/json"
$TOKEN = $login.access_token
$HEADERS = @{ Authorization = "Bearer $TOKEN"; "Content-Type" = "application/json" }

$BATCHES = @(
    @{
        topic = "smoltification"
        urls = @(
            "https://patentimages.storage.googleapis.com/bf/7e/2e/52133100f52562/CN110178768A.pdf"
            "https://agri.nais.net.cn/patentdetails/BCF4621C-DF82-44E4-AF9B-0AD671F2A3CE.html"
            "https://news.ebiotrade.com/2025-6/20250609113223004.htm"
        )
    },
    @{
        topic = "ras-engineering"
        urls = @(
            "https://kci.go.kr/kciportal/landing/article.kci?arti_id=ART003329335"
            "https://pla.caas.cn/coat/resources/detail/1/CAC5EE85-CDC4-4BC5-98D3-202FC14288F8.html"
        )
    },
    @{
        topic = "breeding-genetics"
        urls = @(
            "https://agri.nais.net.cn/patentdetails/24A46831-E433-40A8-AC76-46615EE975D1.html"
            "https://ngdc.cncb.ac.cn/openlb/publication/OLB-PM-32505176"
        )
    },
    @{
        topic = "offshore-farming"
        urls = @(
            "https://wap.eworldship.com/index.php/eworldship/news/article?id=128721"
            "https://online.standard.no/en/ns-9415-2003"
        )
    }
)

$STATS = @{ ok = 0; fail = 0; skipped = 0 }

foreach ($batch in $BATCHES) {
    $topic = $batch.topic
    Write-Host "`n[$topic]" -ForegroundColor Yellow
    foreach ($url in $batch.urls) {
        Write-Host "  $url ... " -NoNewline
        try {
            $body = @{ url = $url } | ConvertTo-Json
            $r = Invoke-RestMethod -Uri "$BASE/api/knowledge/fetch-url" -Method Post -Headers $HEADERS -Body $body -TimeoutSec 60
            Write-Host "OK  scenario=$($r.scenario)  score=$($r.quality_score)  chunks=$($r.chunk_count)" -ForegroundColor Green
            $STATS.ok++
        }
        catch {
            $msg = $_.Exception.Message
            if ($msg -match "409") { Write-Host "SKIP" -ForegroundColor DarkYellow; $STATS.skipped++ }
            else { Write-Host "FAIL $msg" -ForegroundColor Red; $STATS.fail++ }
        }
    }
}

Write-Host "`n===== OK=$($STATS.ok)  FAIL=$($STATS.fail)  SKIP=$($STATS.skipped) =====" -ForegroundColor Cyan
