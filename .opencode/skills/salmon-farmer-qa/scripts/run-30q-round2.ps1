[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$login = Invoke-RestMethod -Uri http://localhost:8000/api/auth/login `
  -Method Post -ContentType "application/json" `
  -Body '{"username":"admin","password":"admin123"}'
$token = $login.access_token

$questions = @(
  # ===== 病害诊断与预警 Q1-Q6（第二轮新题）=====
  @{id=31; cat="病害诊断与预警"; q="水霉病怎么治？我网箱里鱼身上长白毛，水温10度。甲醛、过氧化氢、盐浴哪个效果好？"; want="水霉(Saprolegnia)、10℃高风险、过氧化氢浴、减少机械损伤"},
  @{id=32; cat="病害诊断与预警"; q="IPN（传染性胰腺坏死）对多大的鱼危害最大？有没有疫苗？"; want="仔鱼/幼鱼危害最大、挪威有IPN疫苗、螺旋游动/拖便"},
  @{id=33; cat="病害诊断与预警"; q="海虱在淡水网箱养大西洋鲑会不会出现？如果淡水不死，用什么药？"; want="淡水海虱低风险、阿维菌素/过氧化氢、鲑鱼虱L.salmonis"},
  @{id=34; cat="病害诊断与预警"; q="三文鱼养殖有哪些商业疫苗可以打？ISA、IPN、弧菌病这些都有疫苗吗？"; want="ISA/IPN/弧菌/疥疮病疫苗、注射免疫、挪威商业化"},
  @{id=35; cat="病害诊断与预警"; q="我每天巡池要重点看什么？病鱼早期有什么信号？"; want="摄食行为、体色/黏液、集群、鳃丝、游姿异常"},
  @{id=36; cat="病害诊断与预警"; q="柱状黄杆菌病怎么和水霉病区分？都是体表白斑，我容易看走眼"; want="柱状黄杆菌鳍条/鳃丝尖端坏死、水霉棉絮状菌丝、水温区间不同"},

  # ===== 精准投喂建议 Q7-Q12 =====
  @{id=37; cat="精准投喂建议"; q="饲料颗粒怎么选？200g、500g、1kg、3kg的大西洋鲑分别用多大颗粒？"; want="200g→4mm、500g→5-6mm、1kg→7-8mm、3kg→9-10mm"},
  @{id=38; cat="精准投喂建议"; q="残饵到多少说明喂多了？我水面漂了一成饲料，下一顿要不要减？"; want="残饵>10%减20%、连续3餐>10%停喂排查"},
  @{id=39; cat="精准投喂建议"; q="冬天4度，一天喂几次？每次喂多久？鱼不怎么吃能不能隔天喂？"; want="4℃极低投喂0.3-0.5%BW、日1次或隔日、短时间投喂"},
  @{id=40; cat="精准投喂建议"; q="饲料开封后能放多久？受潮结块了还能喂吗？储存要注意什么？"; want="阴凉干燥、<3个月用完、受潮霉变停用、防鼠防虫"},
  @{id=41; cat="精准投喂建议"; q="溶氧和水温一起变了怎么办？比如水温16℃溶氧才5.5，两个因素都偏离最优区间"; want="溶氧优先原则、16℃+DO<60%叠加停喂、综合决策框架"},
  @{id=42; cat="精准投喂建议"; q="饲料蛋白质和脂肪含量该选多少？200g小鱼和3kg大鱼配方应该不一样吧？"; want="幼鱼蛋白>45%脂肪>25%、成鱼蛋白~38-42%脂肪~30-35%"},

  # ===== 养殖环境调控 Q13-Q18 =====
  @{id=43; cat="养殖环境调控"; q="网箱养殖CO2会高吗？什么时候要注意CO2超标？网箱和大池不一样吧？"; want="网箱一般CO2不累积、水流慢/高密度才需关注、RAS才需重点监测"},
  @{id=44; cat="养殖环境调控"; q="水温昼夜差4度正常吗？上午10度下午14度，鱼受得了吗？"; want="日变幅<3℃理想、>5℃应激、昼夜温差机制"},
  @{id=45; cat="养殖环境调控"; q="溶解氧夜间最低早上回升，为什么？光合作用和水温的关系我怎么利用来安排投喂？"; want="藻类光合/呼吸、凌晨DO最低、午后高峰投喂策略"},
  @{id=46; cat="养殖环境调控"; q="蓝藻水华对三文鱼毒性到底多大？微囊藻毒素安全限值是多少？"; want="微囊藻毒素MC-LR、肝毒性、<1μg/L饮水标准、鱼体累积"},
  @{id=47; cat="养殖环境调控"; q="水体透明度（SD）多少算合格？网箱养三文鱼要求能见度多深？"; want="透明度>2m最好、<1m风险、与TSS和藻类相关"},
  @{id=48; cat="养殖环境调控"; q="换水率（流量）对网箱水质影响大吗？龙羊峡水库水体交换够不够？"; want="流量保证溶氧/废物稀释、大型水库交换好、>0.5m/s流速理想"},

  # ===== 最佳收获时机 Q19-Q24 =====
  @{id=49; cat="最佳收获时机"; q="龙羊峡的鱼收上来要运到西宁再走全国，路上能活多久？运输水温几度？"; want="活鱼运输<10℃、麻醉/冷链、运输时间<24h、运鱼车"},
  @{id=50; cat="最佳收获时机"; q="出口三文鱼要检测哪些药物残留？休药期一般多久？"; want="抗生素休药期(28-90天)、孔雀石绿零容忍、氯霉素禁用"},
  @{id=51; cat="最佳收获时机"; q="三文鱼分级按什么标准？有没有国家标准？大小、颜色、脂肪含量都看？"; want="重量/颜色/脂肪/外观分级、GB或行业标准、SalmoFan 23-27"},
  @{id=52; cat="最佳收获时机"; q="用CO2麻醉好还是冰镇好？宰杀方式对肉质有影响吗？"; want="CO2麻醉/冰镇、击晕放血、应激对僵直/滴水损失影响"},
  @{id=53; cat="最佳收获时机"; q="我场里4.5kg的三文鱼，脂肪含量一般多少？怎么测？"; want="脂肪含量12-18%、近红外(NIR)检测、大理石纹评分"},
  @{id=54; cat="最佳收获时机"; q="夏天30℃拉网收获，鱼出水5分钟就翻肚了，应激反应为什么这么猛？"; want="高温应激+缺氧、>20℃禁止拉网、清晨低温操作"},

  # ===== 专业知识查询 Q25-Q30 =====
  @{id=55; cat="专业知识查询"; q="挪威养一公斤三文鱼成本多少？我们龙羊峡成本比人家贵在哪？"; want="挪威成本~35-45NOK/kg(~€3.5-4.5)、中国饲料/苗种/物流成本高"},
  @{id=56; cat="专业知识查询"; q="AquaBounty基因编辑三文鱼上市了吗？中国允许进口吗？和普通大西洋鲑有什么区别？"; want="AquaBounty 2015 FDA批准、生长快2倍、三倍体不育、中国未批准"},
  @{id=57; cat="专业知识查询"; q="物联网IoT在三文鱼养殖场怎么落地？传感器品牌哪个好？一套下来多少钱？"; want="溶氧/温度/氨氮传感器、自动投喂、视频监控、数万-数十万元"},
  @{id=58; cat="专业知识查询"; q="养殖三文鱼Omega-3含量是不是在下降？现在100g三文鱼含多少EPA+DHA？"; want="从2005年~2g降到~1g/100g、饲料鱼油替代影响、仍是优质来源"},
  @{id=59; cat="专业知识查询"; q="全球三文鱼价格现在多少钱一公斤？2025年挪威出口价大概多少？"; want="挪威~60-90NOK/kg、波动大、2025年氛围、Fish Pool指数"},
  @{id=60; cat="专业知识查询"; q="龙羊峡的FCR是多少？跟挪威Mowi、智利Australis比处于什么水平？"; want="龙羊峡FCR~1.33-1.5、Mowi~1.2-1.3、智利~1.3-1.5"}
)

Write-Output "`n============================================"
Write-Output "  老李 30 题测试 — 第二轮"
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

$outPath = "C:\Users\ASUS\Documents\salmon-feeding-system\.opencode\skills\salmon-farmer-qa\results\30q-round2-results.json"
$outDir = Split-Path $outPath -Parent
if (!(Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
$results | ConvertTo-Json -Depth 3 | Set-Content -Path $outPath -Encoding UTF8
Write-Output "`n========== 第二轮结果已保存: $outPath =========="
