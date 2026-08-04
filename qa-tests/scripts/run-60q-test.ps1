[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# ========== Step 1: Login ==========
$login = Invoke-RestMethod -Uri http://localhost:8000/api/auth/login `
  -Method Post -ContentType "application/json" `
  -Body '{"username":"admin","password":"admin123"}'
$token = $login.access_token
Write-Output "TOKEN: $($token.Substring(0,20))..."

# ========== Step 2: 60 Questions ==========
$questions = @(
  # ===== 场景一：病害诊断与预警（Q1-Q12）=====
  @{id=1; cat="病害诊断与预警"; q="我龙羊峡网箱里最近发现几条大西洋鲑鳃部黏液特别多，鳃丝发白，鱼老在水面游，这是不是AGD？怎么确诊？"},
  @{id=2; cat="病害诊断与预警"; q="大西洋鲑身上出现白色斑块、尾鳍烂边，水温12度，这是什么病？用什么药？"},
  @{id=3; cat="病害诊断与预警"; q="听说三文鱼会得传染性胰腺坏死病IPN，刚开口的仔鱼怎么判断有没有中招？死亡率多高？"},
  @{id=4; cat="病害诊断与预警"; q="ISA（传染性鲑鱼贫血）在国内发生过吗？早期症状是什么？如果怀疑有ISA我该怎么办？"},
  @{id=5; cat="病害诊断与预警"; q="我的网箱里鱼体表长了白毛、棉絮一样的东西，是不是水霉病？水温多少度容易发？怎么治？"},
  @{id=6; cat="病害诊断与预警"; q="低温期6度左右三文鱼容易得什么病？我上周死了几十条，腹部发红、有腹水"},
  @{id=7; cat="病害诊断与预警"; q="柱状黄杆菌和嗜冷黄杆菌有什么区别？我龙羊峡夏天和冬天哪个风险大？"},
  @{id=8; cat="病害诊断与预警"; q="海虱（sea lice）在青海淡水网箱养殖的大西洋鲑身上会出现吗？淡水能不能杀死海虱？"},
  @{id=9; cat="病害诊断与预警"; q="我鱼场想做病害监测预警系统，需要监控哪些水质指标？溶氧、水温、氨氮之外还看什么？"},
  @{id=10; cat="病害诊断与预警"; q="大西洋鲑肠道发红、肛门红肿、摄食下降，200g的苗种，是不是肠炎？用抗生素还是益生菌？"},
  @{id=11; cat="病害诊断与预警"; q="三文鱼立克次体败血症（SRS）是什么病？智利那边的，中国淡水养殖会得吗？"},
  @{id=12; cat="病害诊断与预警"; q="发现病鱼后你们推荐怎么处理？捞出销毁还是隔离？有什么无害化处理标准？"},

  # ===== 场景二：精准投喂建议（Q13-Q24）=====
  @{id=13; cat="精准投喂建议"; q="夏天下午两点，水温18度，溶氧4.2，200g的大西洋鲑，网箱养殖，能不能喂？喂多少？"},
  @{id=14; cat="精准投喂建议"; q="我的鱼从200g长到1kg，用Azevedo模型，水温13度条件下每日投喂率变化曲线是怎样的？"},
  @{id=15; cat="精准投喂建议"; q="溶氧突然从7掉到3.5 mg/L，但我饲料已经撒下去了，鱼还在吃，要不要停？"},
  @{id=16; cat="精准投喂建议"; q="我场里一天投喂三次（早中晚），冬天水温4度时是不是可以减少到一天一次？"},
  @{id=17; cat="精准投喂建议"; q="大西洋鲑800g，水温15度，用Biomar投喂表的话每天喂多少克饲料？用哪号颗粒最合适？"},
  @{id=18; cat="精准投喂建议"; q="投喂率计算时用的是鱼的实际体重还是标准体重？如果我的鱼偏瘦，要不要多喂？"},
  @{id=19; cat="精准投喂建议"; q="溶氧昼夜变化很大，白天9 mg/L凌晨最低到5 mg/L，我凌晨那顿要不要减量？减多少？"},
  @{id=20; cat="精准投喂建议"; q="FCR和eFCR的区别是什么？我场里算FCR的时候饲料重量是按湿重还是干重算？"},
  @{id=21; cat="精准投喂建议"; q="养殖密度有没有推荐？我200g的鱼现在放每立方水体放多少尾合适？"},
  @{id=22; cat="精准投喂建议"; q="换饲料品牌要注意什么？我现在Biomar换到Skretting，能不能直接切？"},
  @{id=23; cat="精准投喂建议"; q="夏天高温期超过20度，大西洋鲑是不是应该停喂？高温应激会有什么后果？"},
  @{id=24; cat="精准投喂建议"; q="我是自动投喂机，Azevedo模型和FAO投喂表，哪个公式更适合龙羊峡高原水库环境？"},

  # ===== 场景三：养殖环境调控（Q25-Q36）=====
  @{id=25; cat="养殖环境调控"; q="龙羊峡水库冬天水温能到2度，大西洋鲑能活吗？最低耐受水温是多少？"},
  @{id=26; cat="养殖环境调控"; q="夏天水温到20度已经三天了，鱼摄食量明显下降，我该做哪些应急措施？"},
  @{id=27; cat="养殖环境调控"; q="PH一天之内从7.2波动到8.5，这正常吗？对三文鱼有多大影响？"},
  @{id=28; cat="养殖环境调控"; q="二氧化碳在网箱养殖里会有问题吗？什么情况下CO2会高？多高算超标？"},
  @{id=29; cat="养殖环境调控"; q="浊度（TSS）突然升高，水库上游下暴雨冲下来泥沙，对网箱里三文鱼有什么影响？"},
  @{id=30; cat="养殖环境调控"; q="氨氮和亚硝酸盐哪个毒？我测到亚硝酸盐0.5 mg/L，要采取什么措施？"},
  @{id=31; cat="养殖环境调控"; q="溶解氧饱和度超过100%好不好？比如水温12度DO到12 mg/L，鱼会不会气泡病？"},
  @{id=32; cat="养殖环境调控"; q="龙羊峡水库水位波动大，夏天水位下降网箱区水流变慢，会不会影响水质？怎么应对？"},
  @{id=33; cat="养殖环境调控"; q="盐度对三文鱼有多重要？淡水网箱养殖大西洋鲑会缺盐吗？要不要补盐？"},
  @{id=34; cat="养殖环境调控"; q="蓝藻水华在龙羊峡出现过吗？对网箱养三文鱼有什么危害？怎么预防？"},
  @{id=35; cat="养殖环境调控"; q="增氧机什么时候开？是按溶氧阈值自动启停还是一直开着？多大功率够用？"},
  @{id=36; cat="养殖环境调控"; q="换网箱位置有讲究吗？我夏天想把网箱挪到更深的水层，水温能低2-3度，是好办法吗？"},

  # ===== 场景四：最佳收获时机（Q37-Q48）=====
  @{id=37; cat="最佳收获时机"; q="大西洋鲑什么时候收获最划算？看规格、价格、还是生长速度？我龙羊峡一般到4-5kg卖"},
  @{id=38; cat="最佳收获时机"; q="我的鱼现在平均4.2kg，水温10度还在长，但市场价格在跌，是现在捞还是等再长到4.5kg？"},
  @{id=39; cat="最佳收获时机"; q="收获前要不要停食？停食几天？对肉质和运输成活率有什么好处？"},
  @{id=40; cat="最佳收获时机"; q="大西洋鲑从投苗到收获，龙羊峡一般要养多久？100g的苗种养到5kg要几年？"},
  @{id=41; cat="最佳收获时机"; q="夏季高温期能不能拉网收获？对鱼应激有多大？什么温度以下才能安全拉网？"},
  @{id=42; cat="最佳收获时机"; q="收获规格是不是越大越好？我见过6-7kg的大西洋鲑，为什么市场一般只要4-5kg？"},
  @{id=43; cat="最佳收获时机"; q="出口三文鱼对规格和品质有什么特殊要求？新鲜度和颜色（SalmoFan）要达到什么标准？"},
  @{id=44; cat="最佳收获时机"; q="冬季收获好还是夏季收获好？龙羊峡冬天水温低鱼长得慢，但夏天拉网死亡率高"},
  @{id=45; cat="最佳收获时机"; q="我场里想测算最佳经济收获体重，除了FCR还要看什么指标？饲料成本占比多少？"},
  @{id=46; cat="最佳收获时机"; q="三文鱼宰后变化要注意什么？从出水到冰鲜最快多久？僵直期什么时候开始？"},
  @{id=47; cat="最佳收获时机"; q="我的鱼群规格不齐，大小差一倍，是全捞还是分批次？小规格的要不要留到下一批？"},
  @{id=48; cat="最佳收获时机"; q="运输成活率怎么样？龙羊峡拉到西宁再到外地，路上要多久？水温控制几度最好？"},

  # ===== 场景五：专业知识查询（Q49-Q60）=====
  @{id=49; cat="专业知识查询"; q="中国三文鱼养殖产量现在是多少万吨？占全球多少比例？2024年的数据有没有？"},
  @{id=50; cat="专业知识查询"; q="挪威三文鱼养殖每公斤成本大概多少？我们龙羊峡的成本比他们高在哪些地方？"},
  @{id=51; cat="专业知识查询"; q="ASC和BAP认证费贵不贵？从申请到拿证一般要多久？年审频率？"},
  @{id=52; cat="专业知识查询"; q="饲料里鱼粉鱼油的替代技术现在到什么程度了？用藻油和昆虫蛋白替代鱼油鱼粉行不行？"},
  @{id=53; cat="专业知识查询"; q="基因编辑三文鱼（AquaBounty）现在上市了吗？中国允许进口吗？和我们的普通大西洋鲑有什么区别？"},
  @{id=54; cat="专业知识查询"; q="三文鱼养殖的碳排放是多少？每公斤三文鱼碳排放比鸡肉、猪肉、牛肉高还是低？"},
  @{id=55; cat="专业知识查询"; q="国内除了龙羊峡还有哪里养大西洋鲑？山东的深远海养三文鱼是用的什么技术？"},
  @{id=56; cat="专业知识查询"; q="声呐技术在水产养殖上有哪些应用？能用来数鱼、测生物量吗？我场里想上一套"},
  @{id=57; cat="专业知识查询"; q="深海养殖和RAS陆基养殖哪个成本低？挪威现在用半潜式养殖工船的多不多？"},
  @{id=58; cat="专业知识查询"; q="三文鱼的Omega-3含量是不是在下降？现在养殖三文鱼和野生三文鱼Omega-3差多少？"},
  @{id=59; cat="专业知识查询"; q="物联网IoT在三文鱼养殖里能干吗？传感器、自动投喂、远程监控，哪家方案靠谱？"},
  @{id=60; cat="专业知识查询"; q="未来五年三文鱼养殖行业最大的风口是什么？像我这样传统网箱养殖的要往哪个方向转型？"}
)

Write-Output "`n========== 老李60题大测试开始 =========="
$total = $questions.Count
$results = @()

for ($i = 0; $i -lt $total; $i++) {
  $q = $questions[$i]
  $num = $q.id
  $cat = $q.cat
  $question = $q.q
  Write-Output "`n===== Q${num} [$cat] ====="
  Write-Output "> $question"
  
  try {
    $resp = Invoke-WebRequest -Uri http://localhost:8000/api/qa/ask `
      -Method Post -ContentType "application/json" `
      -TimeoutSec 90 `
      -Headers @{Authorization = "Bearer $token"} `
      -Body (ConvertTo-Json @{question = $question})
    
    $raw = [System.Text.Encoding]::UTF8.GetString($resp.RawContentStream.ToArray())
    $events = $raw -split "`n" | Where-Object { $_ -match '^data:' }
    $content = ($events | ForEach-Object { ($_ -replace '^data:\s*', '') } |
      Where-Object { $_ -ne '[DONE]' -and $_ -ne '' } |
      ForEach-Object { try { ($_ | ConvertFrom-Json).content } catch { $_ } }) -join ''
    
    if ([string]::IsNullOrWhiteSpace($content)) {
      $content = "[空答案]"
    }
    
    $len = [Math]::Min(300, $content.Length)
    Write-Output "ANSWER: $($content.Substring(0, $len))..."
    if ($content.Length -gt 300) { Write-Output "  (truncated, total $($content.Length) chars)" }
    
    $results += @{
      id = $num
      category = $cat
      question = $question
      answer = $content
      answer_len = $content.Length
    }
  } catch {
    Write-Output "ERROR: $($_.Exception.Message)"
    $results += @{
      id = $num
      category = $cat
      question = $question
      answer = "ERROR: $($_.Exception.Message)"
      answer_len = 0
    }
  }
  
  # Progress
  Write-Output "  Progress: $($i+1)/$total"
  
  # Brief pause to avoid overwhelming server
  Start-Sleep -Milliseconds 500
}

# ========== Step 3: Save Results ==========
$outPath = "C:\Users\ASUS\Documents\salmon-feeding-system\.opencode\skills\salmon-farmer-qa\results\60q-results.json"
$outDir = Split-Path $outPath -Parent
if (!(Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
$results | ConvertTo-Json -Depth 3 | Set-Content -Path $outPath -Encoding UTF8
Write-Output "`n========== 结果已保存: $outPath =========="
Write-Output "共 $($results.Count) 题完成"
