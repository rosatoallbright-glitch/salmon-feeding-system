[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# ========== Login ==========
$login = Invoke-RestMethod -Uri http://localhost:8000/api/auth/login `
  -Method Post -ContentType "application/json" `
  -Body '{"username":"admin","password":"admin123"}'
$token = $login.access_token

# ========== 30 Questions (5 scenes x 6) ==========
$questions = @(
  # ===== 病害诊断与预警 Q1-Q6 =====
  @{id=1; cat="病害诊断与预警"; q="我龙羊峡网箱里发现几条大西洋鲑鳃部黏液特别多、鳃丝发白，鱼老在水面游，是不是AGD？怎么确诊？"; want="AGD、Paramoeba perurans、鳃刮片镜检、PCR、RTG分级、淡水浴";},
  @{id=2; cat="病害诊断与预警"; q="低温期6度左右三文鱼容易得什么病？我上周死了几十条，腹部发红、有腹水"; want="嗜冷黄杆菌（Flavobacterium psychrophilum）、低温4-15℃高发、药敏试验";},
  @{id=3; cat="病害诊断与预警"; q="ISA（传染性鲑鱼贫血）在国内发生过吗？早期症状是什么？怀疑有ISA我该怎么办？"; want="OIE列管、贫血/鳃苍白/肝脾肿大/死亡率90%、上报/隔离/RT-qPCR检测";},
  @{id=4; cat="病害诊断与预警"; q="三文鱼立克次体败血症（SRS）是什么病？智利那边的，中国淡水养殖会得吗？"; want="SRS明确说明、智利为主、淡水风险判断";},
  @{id=5; cat="病害诊断与预警"; q="大西洋鲑肠道发红、肛门红肿、摄食下降，200g苗种，是不是肠炎？用抗生素还是益生菌？"; want="细菌性肠炎鉴别、抗生素+休药期、益生菌辅助";},
  @{id=6; cat="病害诊断与预警"; q="发现病鱼后推荐怎么处理？捞掉销毁还是隔离？有没有无害化处理标准？"; want="隔离/销毁标准、无害化处理规范";},

  # ===== 精准投喂建议 Q7-Q12 =====
  @{id=7; cat="精准投喂建议"; q="夏天下午两点水温18度溶氧4.2，200g大西洋鲑网箱养殖，能不能喂？喂多少？"; want="DO<4mg/L停喂、溶氧饱和度阈值、增氧措施";},
  @{id=8; cat="精准投喂建议"; q="溶氧突然从7掉到3.5mg/L，但饲料已经撒下去了，鱼还在吃，要不要停？"; want="紧急停喂、增氧、40%饱和度应急";},
  @{id=9; cat="精准投喂建议"; q="大西洋鲑800g水温15度，用Biomar投喂表的话每天喂多少克饲料？用哪号颗粒？"; want="Biomar投喂表、日投喂率0.7-1.0%、颗粒6-9mm";},
  @{id=10; cat="精准投喂建议"; q="FCR和eFCR区别是什么？我场里算FCR饲料按湿重还是干重？"; want="bFCR含死亡个体、eFCR不含、行业惯例含死亡/干重";},
  @{id=11; cat="精准投喂建议"; q="夏天高温期超过20度，大西洋鲑应不应该停喂？高温应激有什么后果？"; want="停喂/大幅减量、应激反应/拒食、遮阳降温";},
  @{id=12; cat="精准投喂建议"; q="自动投喂机用Azevedo模型还是FAO投喂表？哪个更适合龙羊峡高原水库？"; want="Azevedo更优、温度动态修正、FAO静态";},

  # ===== 养殖环境调控 Q13-Q18 =====
  @{id=13; cat="养殖环境调控"; q="龙羊峡水库冬天水温能到2度，大西洋鲑能活吗？最低耐受水温是多少？"; want="耐受下限约-1~0℃、<2℃风险、中国高原水库越冬经验";},
  @{id=14; cat="养殖环境调控"; q="PH一天之内从7.2波动到8.5，这对三文鱼有多大影响？"; want="日波动>0.5应激、pH>8.5氨毒性增强、鳃损伤";},
  @{id=15; cat="养殖环境调控"; q="氨氮和亚硝酸盐哪个毒？我测到亚硝酸盐0.5mg/L要采取什么措施？"; want="NH3-N危险>0.05mg/L、NO2-N>0.5mg/L危险、换水增氧";},
  @{id=16; cat="养殖环境调控"; q="浊度突然升高，水库上游暴雨冲下来泥沙，对网箱三文鱼有什么影响？"; want="鳃刺激/应激、黏液增多、监测/暂停投喂";},
  @{id=17; cat="养殖环境调控"; q="盐度对三文鱼有多重要？淡水网箱养殖大西洋鲑会缺盐吗？要不要补盐？"; want="渗透压调节、淡水养殖挑战/无需补盐、鳃氯细胞";},
  @{id=18; cat="养殖环境调控"; q="增氧机该什么时候开？按溶氧阈值自动启停还是一直开着？"; want="DO饱和度分级、60%/50%/40%三级、自动启停推荐";},

  # ===== 最佳收获时机 Q19-Q24 =====
  @{id=19; cat="最佳收获时机"; q="大西洋鲑什么时候收获最划算？看规格、价格、还是生长速度？"; want="最佳经济收获体重、边际成本=边际收益、FCR拐点";},
  @{id=20; cat="最佳收获时机"; q="收获前要不要停食？停几天？对肉质和运输成活率有什么好处？"; want="停食24-72h、排空肠道、减少运输氨排放";},
  @{id=21; cat="最佳收获时机"; q="大西洋鲑从投苗到收获，龙羊峡一般养多久？100g苗种养到5kg要几年？"; want="18-24个月、温度积分、12℃约2年";},
  @{id=22; cat="最佳收获时机"; q="收获规格是不是越大越好？为什么市场一般只要4-5kg？"; want="大规格肉质变化、FCR曲线后期上升、市场需求";},
  @{id=23; cat="最佳收获时机"; q="出口三文鱼品质要求？SalmoFan色度要到多少才合格？"; want="SalmoFan 23-27、脂肪含量、新鲜度标准";},
  @{id=24; cat="最佳收获时机"; q="三文鱼宰后处理注意什么？从出水到冰鲜最快多久？僵直期什么时候？"; want="宰后僵直6-24h、冰鲜0-4℃、排酸/冷链";},

  # ===== 专业知识查询 Q25-Q30 =====
  @{id=25; cat="专业知识查询"; q="中国三文鱼养殖年产量现在多少万吨？占全球比例？2024年数据有吗？"; want="中国~4万吨、全球~300万吨、~1.3%";},
  @{id=26; cat="专业知识查询"; q="ASC和BAP认证费贵不贵？从申请到拿证多久？年审频率？"; want="ASC认证费、半年~1年、年审";},
  @{id=27; cat="专业知识查询"; q="饲料里鱼粉鱼油替代技术到什么程度了？藻油和昆虫蛋白行不行？"; want="FFDR持续下降、藻油DHA/EPA、昆虫蛋白商业化";},
  @{id=28; cat="专业知识查询"; q="国内除了龙羊峡还有哪养大西洋鲑？山东深远海用什么技术？"; want="山东经海/深远海网箱、半潜式工船、RAS企业";},
  @{id=29; cat="专业知识查询"; q="三文鱼养殖碳排放多少？每公斤碳排放比鸡肉猪肉牛肉高还是低？"; want="碳足迹~3-5kg CO2e/kg、低于牛肉~60、高于鸡肉";},
  @{id=30; cat="专业知识查询"; q="Mowi 2024年年报FCR是多少？诺帝克水产在宁波象山的RAS项目一期产量多少吨？"; want="Mowi FCR ~1.2-1.3、诺帝克一期4000吨";}
)

Write-Output "`n============================================"
Write-Output "  老李 30 题知识库测试"
Write-Output "============================================`n"

$results = @()
$total = $questions.Count

for ($i = 0; $i -lt $total; $i++) {
  $q = $questions[$i]
  Write-Output "========== Q$($q.id) [$($q.cat)] =========="
  Write-Output "问: $($q.q)"
  
  try {
    $resp = Invoke-WebRequest -Uri http://localhost:8000/api/qa/ask `
      -Method Post -ContentType "application/json" -TimeoutSec 90 `
      -Headers @{Authorization = "Bearer $token"} `
      -Body (ConvertTo-Json @{question = $q.q})
    
    $raw = [System.Text.Encoding]::UTF8.GetString($resp.RawContentStream.ToArray())
    $events = $raw -split "`n" | Where-Object { $_ -match '^data:' }
    $content = ($events | ForEach-Object { ($_ -replace '^data:\s*', '') } |
      Where-Object { $_ -ne '[DONE]' -and $_ -ne '' } |
      ForEach-Object { try { ($_ | ConvertFrom-Json).content } catch { $_ } }) -join ''
    
    if ([string]::IsNullOrWhiteSpace($content)) { $content = "[空答案]" }
    
    Write-Output "答: $($content.Substring(0, [Math]::Min(200, $content.Length)))..."
    Write-Output "  (共 $($content.Length) 字)`n"
    
    $results += @{
      id = $q.id; category = $q.cat; question = $q.q
      answer = $content; want = $q.want; answer_len = $content.Length
    }
  } catch {
    Write-Output "答: [ERROR] $($_.Exception.Message)`n"
    $results += @{
      id = $q.id; category = $q.cat; question = $q.q
      answer = "ERROR: $($_.Exception.Message)"; want = $q.want; answer_len = 0
    }
  }
  
  Write-Output "  进度: $($i+1)/$total"
  Start-Sleep -Milliseconds 800
}

# Save
$outPath = "C:\Users\ASUS\Documents\salmon-feeding-system\.opencode\skills\salmon-farmer-qa\results\30q-results.json"
$outDir = Split-Path $outPath -Parent
if (!(Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
$results | ConvertTo-Json -Depth 3 | Set-Content -Path $outPath -Encoding UTF8
Write-Output "`n========== 结果已保存: $outPath =========="
