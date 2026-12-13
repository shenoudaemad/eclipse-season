# eclipse-season · موسم الكسوف

<div dir="rtl">

**قمر صناعي صغير في مدار ٥٥٠ كم: هيعيش سنة كاملة، ولا هيموت في موسم الكسوف؟ الأداة دي بتحاكي الطاقة والحرارة والكسوف سنة كاملة، وبتقولك أصغر تصميم بيعيش.**

جرّبها في ٣٠ ثانية: <https://shenoudaemad.github.io/eclipse-season/>

## المشكلة

في موسم الكسوف القمر بيدخل ظل الأرض حوالي ٣٥ دقيقة في كل دورة، ١٥ مرة في اليوم. البطارية بتنزل، والحرارة بتنزل معاها، والسخانات بتشتغل عشان تحمي البطارية من البرد. بس السخانات بتسحب من نفس البطارية اللي بتنزل أصلاً. يعني القمر ممكن يموت من البرد وهو عنده طاقة، أو يموت لأن السخان اللي بيحميه فضّى البطارية. الحاسبة دي بتحاكي السنة كلها وتقولك أنهي واحد فيهم هيحصل، وإمتى.

## جرّبها

افتح اللينك فوق، أو نزّل الريبو وافتح `index.html`. مفيش مكتبات ولا مفتاح ولا سيرفر.

```bash
git clone https://github.com/shenoudaemad/eclipse-season
cd eclipse-season
python3 model.py      # التصميم الافتراضي سنة كاملة + أصغر تصميم بيعيش
python3 verify.py     # فحوصات الفيزياء
```

## الموديل

السلسلة كاملة، من المدار لحد الحرارة:

```
الدورة        T = 2π√(r³/μ)
بيتا          sin β = cos δ · sin i · sin(Ω − α) + sin δ · cos i
انحدار العقدة  dΩ/dt = −1.5 · n · J2 · (Re/r)² · cos i
نسبة الكسوف    f = (1/π) · arccos( √(h² + 2·Re·h) / (r·cos β) )
الطاقة        الشحن = إنتاج اللوح − الحمل − السخان، مع فقد دائري في البطارية
الحرارة       عقدة واحدة: شمس + ألبيدو + أشعة أرضية + حمل داخلي + سخان − إشعاع
```

الزمن خطوة ٦٠ ثانية على ٣٦٥ يوم، والبحركة اليومية بتيجي من ميل الشمس وانحدار العقدة، فموسم الكسوف بيبدأ وينتهي لوحده.

## أرقام محسوبة

| التصميم | بيعيش؟ | أقل شحن | اليوم | الحرارة |
|---|---|---|---|---|
| الافتراضي: ١٠ وات/ساعة، لوح ٠.١٤ م²، سخان ٤ وات | آه | ٢٢.١٪ | ١٢٠ | ‎−6.0 .. 19.3 °م |
| بطارية ٦٠ وات/ساعة | آه | ٦٨.٨٪ | ١ | ‎−6.0 .. 19.3 °م |
| **سخان ١٠ وات** | **لأ** | **٠٪** | **٢٤** | ‎−3.5 .. 19.3 °م |
| لوح ٠.٢٤ م² | آه | ٢٢.١٪ | ١٢٠ | ‎−6.0 .. 19.3 °م |
| مدار قطبي ٩٨° | آه | ٢٩.١٪ | ٣٠٢ | ‎−1.9 .. 19.3 °م |
| مدار ٤٠٠ كم | آه | ٣٠.٣٪ | ٧٢ | ‎−5.8 .. 19.3 °م |

الحالة اللي مش بديهية: **سخان أقوى بيقتل القمر.** السخان ٤ وات بيخليه يعيش السنة بـ٢٢٪ فاضلة. السخان ١٠ وات بيخلي البطارية تفضي في يوم ٢٤، لأن السخان نفسه بيسحب من البطارية اللي بيحميها. ونفس الحكاية في اللوح: لوح أكبر مش بيساعد هنا، لأن اللي بيحدد القاع هو طاقة موسم الكسوف مش إنتاج الشمس.

والأداة بتحسب **أصغر تصميم بيعيش**: أقل بطارية ٧.٤ وات/ساعة، أصغر لوح ٠.١٢٣ م²، ومدى السخان اللي بيعيش ٢–٥ وات. برّه المدى ده إما بيموت برد أو بيموت بطارية.

## الحدود الصادقة

- **مدار دائري بس.** مفيش شذوذ، ولا مناورات، ولا هبوط في الارتفاع مع الوقت.
- **الحرارة عقدة واحدة.** القمر كله درجة حرارة واحدة؛ الأقمار الحقيقية فيها أسطح بدرجات مختلفة، والفرق ده مهم.
- **ظل أسطواني.** الأرض مش كورة كاملة والغلاف الجوي بيضيف شوية ضوء في الكسوف.
- **شمس ثابتة** ١٣٦١ وات/م²، من غير دورة نشاط شمسي.
- **بطارية مثالية:** مفيش شيخوخة، ولا حد أدنى للتيار، ولا حد لسرعة الشحن في البرد.
- **السخان مفتاح تشغيل/إيقاف** عند درجة حرارة واحدة، مش متحكم تناسبي.
- **الأرقام الافتراضية افتراضات معلنة**، مش تصميم حقيقي ولا مواصفات مكوّن.

## الملفات

| الملف | إيه فيه |
|---|---|
| `index.html` | الواجهة: الحكم، شارت السنة، شارت الكسوف، جدول التصميم، عربي وإنجليزي |
| `model.js` | الموديل، شغال في المتصفح وفي node |
| `model.py` | نفس الموديل بايثون + سطر أوامر |
| `verify.py` | فحوصات: الكسوف ضد محاكاة ظل ثلاثية الأبعاد، الحرارة، البطارية، الاتجاهات، الحلّالات |

## الرخصة

MIT.

</div>

---

# eclipse-season (English)

**A small satellite at 550 km: does it survive a year, or die in the eclipse season?**

Live: <https://shenoudaemad.github.io/eclipse-season/>

## The problem

In eclipse season the satellite spends about 35 minutes of every orbit in Earth's shadow, fifteen times a day. The battery drains, the temperature falls with it, and the heaters switch on to protect the battery from the cold. But the heaters draw from the same battery that is already draining. The spacecraft can freeze while it still has power, or die because the heater that was protecting it emptied the battery. This simulates the whole year and says which one happens, and when.

## Try it

Open the live link, or clone and open `index.html`. No libraries, no key, no server.

```bash
git clone https://github.com/shenoudaemad/eclipse-season
cd eclipse-season
python3 model.py
python3 verify.py
```

## The model

```
orbit        T = 2π√(r³/μ)
beta         sin β = cos δ · sin i · sin(Ω − α) + sin δ · cos i
node drift   dΩ/dt = −1.5 · n · J2 · (Re/r)² · cos i
eclipse      f = (1/π) · arccos( √(h² + 2·Re·h) / (r·cos β) )
power        charge = array − load − heater, with round-trip losses
thermal      one node: solar + albedo + Earth IR + internal load + heater − radiation
```

Sixty-second steps across 365 days. The seasons come from the sun's declination and the J2 node drift, so the eclipse season starts and ends on its own.

## Worked numbers

| Design | Survives | Lowest charge | Day | Temperature |
|---|---|---|---|---|
| default: 10 Wh, 0.14 m² array, 4 W heater | yes | 22.1% | 120 | −6.0 to 19.3 °C |
| 60 Wh battery | yes | 68.8% | 1 | −6.0 to 19.3 °C |
| **10 W heater** | **no** | **0%** | **24** | −3.5 to 19.3 °C |
| 0.24 m² array | yes | 22.1% | 120 | −6.0 to 19.3 °C |
| polar 98° | yes | 29.1% | 302 | −1.9 to 19.3 °C |
| 400 km orbit | yes | 30.3% | 72 | −5.8 to 19.3 °C |

The counter-intuitive one: **a stronger heater kills it.** Four watts gets the satellite through the year with 22% left. Ten watts empties the battery on day 24, because the heater draws from the battery it is protecting. A bigger array does not help either: the floor is set by the energy of the eclipse season, not by the array.

The tool also solves for the smallest design that survives: a 7.4 Wh battery, a 0.123 m² array, and a heater window of 2–5 W. Outside that window it either freezes or runs the battery flat.

## Honest limits

- **Circular orbit only.** No eccentricity, no manoeuvres, no altitude decay.
- **One thermal node.** The whole satellite is one temperature; real spacecraft have surfaces at different temperatures and that matters.
- **Cylindrical shadow.** Earth is not a perfect sphere and the atmosphere adds some light in eclipse.
- **Constant sun** at 1361 W/m², with no solar cycle.
- **An ideal battery:** no ageing, no minimum current, no charge limit when cold.
- **A thermostat heater**, on or off at one temperature, not a proportional controller.
- **Every default is a stated assumption**, not a real design or a component datasheet.

## Licence

MIT.
