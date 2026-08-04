[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$login = Invoke-RestMethod -Uri http://localhost:8000/api/auth/login `
  -Method Post -ContentType "application/json" `
  -Body '{"username":"admin","password":"admin123"}'
$token = $login.access_token

$questions = @(
  # ===== 病害诊断与预警 — 生物安全+免疫 Q61-Q66 =====
  @{id=61; cat="病害诊断与预警"; q="网箱养殖的生物安全怎么做？人员进出、工具消毒有没有标准流程？外来参观的人怎么管控？"; want="脚踏消毒池/更衣、工具分区、外来人员登记隔离期、生物安全分级"},
  @{id=62; cat="病害诊断与预警"; q="大西洋鲑的疫苗怎么打？注射还是浸泡？多大的鱼打？打完多久产生免疫力？"; want="注射免疫为主(0.1mL/尾)、50-100g时打、2-6周免疫、加强针"},
  @{id=63; cat="病害诊断与预警"; q="鱼体表有溃疡、鳃发白，我想用抗生素药浴行不行？药浴浓度和浸泡时间怎么定？"; want="药浴有休药期、过氧化氢替代趋势、氟苯尼考药浴剂量、减少抗生素"},
  @{id=64; cat="病害诊断与预警"; q="水温突变应激会不会诱发疾病？我场里秋天降温一周掉8度，要不要提前预防？"; want="温度骤变免疫抑制、慢性应激→条件致病菌暴发、维生素C/免疫增强剂预防"},
  @{id=65; cat="病害诊断与预警"; q="有没有针对三文鱼寄生虫的预防方案？除了海虱，淡水里会不会有锚头蚤、鱼虱？"; want="淡水寄生桡足类(锚头蚤/中华蚤)、定期检查鳍条鳃丝、敌百虫禁用三文鱼"},
  @{id=66; cat="病害诊断与预警"; q="病害监测能不能用AI？水下摄像头自动识别病鱼靠谱吗？现在有什么现成方案？"; want="AI视觉识别游姿/体色异常、iFarm/iAqua/水下机器人、早期预警"},

  # ===== 精准投喂建议 — 饲料添加剂+消化 Q67-Q72 =====
  @{id=67; cat="精准投喂建议"; q="虾青素加多少能保证肉色够红？天然的和合成的有什么区别？一吨饲料要加多少克？"; want="虾青素40-80mg/kg饲料、合成与天然生物利用率无显著差异、SalmoFan色度23-27"},
  @{id=68; cat="精准投喂建议"; q="益生菌、免疫多糖这些东西加在饲料里有没有用？我场里想降低抗生素用量"; want="芽孢杆菌/乳酸菌改善肠道、β-葡聚糖增强免疫、功能性饲料添加剂、减抗趋势"},
  @{id=69; cat="精准投喂建议"; q="三文鱼消化酶跟水温有关系吗？低温4度时消化慢，是不是该换低温配方的饲料？"; want="低温蛋白酶/脂肪酶活性降低、低水温用高消化率配方、脂肪源选择(鱼油>植物油)"},
  @{id=70; cat="精准投喂建议"; q="饲料的消化能（DE）和代谢能（ME）有什么区别？大西洋鲑饲料消化能一般多高？"; want="DE=摄入-粪便、ME=DE-尿鳃排泄、鲑鱼饲料DE 20-24MJ/kg、能量蛋白比"},
  @{id=71; cat="精准投喂建议"; q="我的鱼有时候抢食很猛有时候不爱吃，是不是该用需求式投喂？自动投喂机怎么识别鱼想不想吃？"; want="需求式投喂(自需投饵)、残饵传感器/声学摄食监测、AI自适应投喂"},
  @{id=72; cat="精准投喂建议"; q="饲料里加胆汁酸、酶制剂有没有用？听说能提高脂肪消化率？"; want="胆汁酸促脂肪乳化吸收、植酸酶降抗营养因子、非淀粉多糖酶(NSP酶)、提高FCR 3-8%"},

  # ===== 养殖环境调控 — 深水+特殊水质 Q73-Q78 =====
  @{id=73; cat="养殖环境调控"; q="龙羊峡水库水深近百米，不同水层的溶氧和温度差多少？夏天该把网箱放多深？"; want="温跃层(夏季15-25m)、深水层低DO、网箱深度15-25m平衡温氧、深水抗风浪"},
  @{id=74; cat="养殖环境调控"; q="碱度和硬度重要吗？龙羊峡水库的水是硬水还是软水？要不要调节？"; want="碱度>50mg CaCO3/L缓冲pH、总硬度、高原水库一般中等硬度、无需特别调节"},
  @{id=75; cat="养殖环境调控"; q="硫化氢（H2S）在网箱底部会不会积累？什么情况下会产生？对三文鱼致命吗？"; want="H2S底泥厌氧产生、高密度+残饵粪便→硫化氢、<0.002mg/L安全、剧毒"},
  @{id=76; cat="养殖环境调控"; q="总悬浮物（TSS）和浊度是一回事吗？网箱养三文鱼TSS要控制在多少？"; want="TSS与浊度正相关但不同、TSS<25mg/L安全、>80mg/L鳃损伤、暴雨后监测"},
  @{id=77; cat="养殖环境调控"; q="网箱养殖的粪便和残饵怎么处理？会不会造成水库富营养化？有没有环保要求？"; want="网箱布局防沉积过度、底泥监测、大型水库自净能力强、环评要求"},
  @{id=78; cat="养殖环境调控"; q="光照对三文鱼生长有影响吗？龙羊峡高原紫外线强，要不要遮光？"; want="光照周期影响性成熟/生长、24h光照促生长/延迟性成熟、高原UV可能不利、遮光网"},

  # ===== 最佳收获时机 — 加工+品质+运输 Q79-Q84 =====
  @{id=79; cat="最佳收获时机"; q="三文鱼刺身的颜色、口感、脂肪分布怎么客观评价？有没有像牛肉一样的大理石纹评分？"; want="挪威Quality Cut标准、SalmoFan色度、脂肪大理石纹评分(1-5)、质构仪测硬度"},
  @{id=80; cat="最佳收获时机"; q="冰鲜三文鱼的保质期多长？从出水到餐桌最长能放几天？怎么延长？"; want="冰鲜0-4℃保质10-14天、真空/气调包装(CO2/N2)延长至21天、冷链不可断"},
  @{id=81; cat="最佳收获时机"; q="冷冻三文鱼和冰鲜三文鱼品质差多少？出口走海运是不是必须冷冻？"; want="冷冻影响质地(冰晶破坏细胞)、-60℃超低温冻结品质好、海运冷冻为主、空运冰鲜"},
  @{id=82; cat="最佳收获时机"; q="三文鱼加工副产物（鱼头鱼骨内脏）能做什么？有没有高值化利用的路子？"; want="鱼油提取(Omega-3)、鱼粉/鱼溶浆、胶原蛋白/硫酸软骨素、酶解蛋白肽"},
  @{id=83; cat="最佳收获时机"; q="想直接卖冰鲜整鱼、鱼柳、刺身三段式产品，加工车间要满足什么卫生标准？"; want="HACCP体系、GMP车间、ISO 22000、出口备案、微生物(菌落/大肠/致病菌)控制"},
  @{id=84; cat="最佳收获时机"; q="电商直播卖三文鱼靠谱吗？冷链配送最后一公里怎么解决？"; want="冷链包装(冰袋+保温箱)、同城2h达、顺丰冷链全国24h、温度记录仪全程监控"},

  # ===== 专业知识查询 — 行业纵深+前沿 Q85-Q90 =====
  @{id=85; cat="专业知识查询"; q="三文鱼养殖能不能实现碳中和？Mowi、Cermaq这些大企业在碳减排上做了什么？"; want="Mowi ESG报告、电动工作船/混合动力、饲料碳足迹占80%、2030碳中和目标"},
  @{id=86; cat="专业知识查询"; q="挪威三文鱼养殖牌照（许可证）怎么拿？一个牌照能养多少吨？价格多少钱？"; want="挪威MTB牌照(最大允许生物量)、2024牌照价约NOK 150-200M/780吨、增长牌照(绿牌)"},
  @{id=87; cat="专业知识查询"; q="半潜式养殖工船和传统网箱比有什么优势？中国造的'深蓝'系列工船能养多少吨？"; want="工船抗台风/可移动/深水、深蓝1号5万m³、国信系列10万吨级、智能化投喂起捕"},
  @{id=88; cat="专业知识查询"; q="三文鱼选育种现在到什么程度了？有没有抗病品系、高Omega-3品系？"; want="基因组选择(GS)、QTL标记、抗IPN/ISA品系、AquaGen/SalmoBreed/Benchmark、全雌三倍体"},
  @{id=89; cat="专业知识查询"; q="全球三文鱼养殖行业前十大企业是哪些？Mowi排第一，第二第三呢？中国有企业进前十吗？"; want="Mowi(55.9万t)>SalMar>Lerøy>Cermaq>Bakkafrost...、中国无前十、佳沃(澳交所体量5-8万t)"},
  @{id=90; cat="专业知识查询"; q="五年后三文鱼养殖会是怎样的？陆基RAS会取代传统网箱吗？深远海和RAS哪个是方向？"; want="RAS陆基占比从<5%→15-20%、网箱仍是主力、深远海三文鱼是增长点、挪威开放离岸养殖区"}
)

Write-Output "`n============================================"
Write-Output "  老李 30 题测试 — 第三轮（纵深+前沿）"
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

$outPath = "$env:USERPROFILE\Documents\salmon-feeding-system\qa-tests\results\30q-round3-results.json"
$results | ConvertTo-Json -Depth 3 | Set-Content -Path $outPath -Encoding UTF8
Write-Output "`n========== 第三轮结果已保存: $outPath =========="
