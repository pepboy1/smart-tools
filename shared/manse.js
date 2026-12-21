/*!
 * manse.js — 정통사주 · 궁합 공용 정밀 만세력 엔진 (순수 JS, 외부 API·CDN 없음)
 *  · 절기: 한국천문연구원(KASI) 「24기 입기 시각(1920–2100), 2026-12-17 판」(1929–2028 구간 사용)
 *  · 음양력: KARI 기준 음양력 데이터(1929–2027 구간 사용)
 *  · 일주: Julian Day Number(=1970-01-01 기준 일수 + 17) mod 60 으로 검증(1900–2027 일치)
 */
(function (global) {
  "use strict";

  /* ══════════════ 1. 상수 ══════════════ */
  var STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"];
  var STEMS_KR = ["갑", "을", "병", "정", "무", "기", "경", "신", "임", "계"];
  var STEM_EL = ["목", "목", "화", "화", "토", "토", "금", "금", "수", "수"];
  var BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"];
  var BRANCHES_KR = ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"];
  var BRANCH_EL = ["수", "토", "목", "목", "토", "화", "화", "토", "금", "금", "토", "수"];
  var EL_CYCLE = ["목", "화", "토", "금", "수"];
  var EL_HANJA = { "목": "木", "화": "火", "토": "土", "금": "金", "수": "水" };
  var TEN_GOD_ORDER = ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"];

  var YEAR_MIN = 1930, YEAR_MAX = 2026;
  var YEAR_2027 = 2027;

  var REGIONS = [
    { key: "seoul", name: "서울", offset: -32 },
    { key: "busan", name: "부산", offset: -24 },
    { key: "incheon", name: "인천", offset: -33 },
    { key: "daegu", name: "대구", offset: -26 },
    { key: "gwangju", name: "광주", offset: -32 },
    { key: "daejeon", name: "대전", offset: -29 },
    { key: "jeju", name: "제주", offset: -34 },
    { key: "custom", name: "해외·직접입력(경도)", offset: null },
    { key: "none", name: "보정 안 함", offset: 0 }
  ];
  function regionOffset(key, lon) {
    if (key === "custom") {
      var l = Number(lon);
      if (isFinite(l)) return Math.round((l - 135) * 4);
      return 0;
    }
    for (var i = 0; i < REGIONS.length; i++) {
      if (REGIONS[i].key === key && REGIONS[i].offset !== null) return REGIONS[i].offset;
    }
    return -32;
  }
  function regionName(key) {
    for (var i = 0; i < REGIONS.length; i++) if (REGIONS[i].key === key) return REGIONS[i].name;
    return "서울";
  }

  /* ══════════════ 2. 만세력 데이터 ══════════════ */
  var TERM_FROM = 1929, TERM_TO = 2028;
  var TERM_STR = "05ra12ix1zlk2x6f3vc44tzn5sww6rsx7qd48oeb9luraiu8060r12sf1zv52xg13vlr4u9a5t6k6s2l7qms8oo19m4kaj4306ak1325204q2xpk3vva4uiu5tg66sc97qwh8oxr9meaajds06k913bt20ed2xz63w4v4usg5tps6slw7r638p7a9mnqajn605pn12h91zjv2x4q3vai4ty55svk6rrq7qbx8od49ltjaisz05zg12r41ztq2xek3vk74u7p5t506s147qlc8oml9m33aj2l0692130p203a2xo23vto4uh65tei6sao7qv08owc9mcuajc906in13a520cp2xxj3w384uqv5toa6skj7r4x8p689mmrajm605ok12g21zik2x3d3v934twn5sty6rq17qab8obn9ls7airq05y712pr1zsa2xd13vin4u675t3j6rzp7qk08old9m20aj1m068412zm20222xmp3vs94ufs5td66s9f7qtu8ov99mbwajbh06i0139k20c02xwn3w244upk5tmw6sj37r3h8p4u9mlfajky05ng12f21zhm2x2d3v7y4tvf5ssr6roy7q9c8oaq9lrcaiqw05xe12p11zrl2xcc3vhv4u595t2g6ryi7qiu8oka9m0zaj0n067712ys201b2xlz3vrh4uev5tc36s867qsj8oty9manaja906gr138b20as2xvi3w144uon5tm06si77r2k8p3x9mkjajk405mm12e71zgq2x1g3v714tuh5srr6rnt7q828o9d9lpyaipk05w412ns1zqd2xb33vgl4u415t1b6rxg7qhr8oj59lzraizc065u12xe1zzw2xkk3vq34udj5taw6s757qrl8ot19m9oaj9806fo1376209m2xu93vzs4un85tkj6sgq7r158p2k9mj7ajiq05l512cn1zf32wzs3v5d4tsv5sq86rmf7q6u8o8b9lp0aiol05v312ml1zoz2x9k3vf14u2f5szp6rvv7qga8ohs9lykaiya064u12wd1zyr2xj93vol4ubx5t966s5d7qpu8orc9m83aj7q06ea135t20872xsr3vy64ulk5tix6sf77qzq8p189mhyajhk05k212bm1ze22wyp3v444trg5son6rkr7q558o6m9lndain105tl12l71znp2x8b3vdq4u115sy76rub7qeq8og99lx3aiws063c12uu1zx72xhr3vn64uaj5t7u6s427qok8oq49m6xaj6n06d6134o20702xrj3vwy4ukc5thm6sds7qy78ozo9mgeajg205im12a71zcm2wx73v2m4tq15snc6rjk7q408o5i9lm8ailw05sg12k11zmh2x703vcd4tzo5swx6rt57qdn8of79lw0aivq062a12tu1zw92xgr3vm34u9c5t6k6s2s7qnc8ooy9m5qaj5d06bu133b205o2xq83vvn4uj15tgd6sco7qx98oyx9mfqajfe05hv129a1zbn2ww63v1l4toy5sm76ric7q2t8o4f9llaail205rn12j51zlh2x5y3vb94tyj5svr6rry7qcf8oe29luzaiut061e12sw1zv52xfj3vks4u825t5e6s1p7qmc8oo09m4waj4p06ba132t20542xpi3vur4ui05tf86sbg7qvz8oxm9mefaje505gq128a1zap2wv73v0i4tnq5skx6rh57q1o8o3b9lk7aijy05qi12i21zkf2x4w3va64txe5suj6rqp7qb88ocx9ltvaitq060c12rv1zu62xel3vjt4u705t456s0b7qku8omh9m3daj35069q1317203i2xnx3vt84ugj5tdu6sa37qun8owa9md5ajcw05fh126z1z9b2wtr3uz24tmb5sjk6rfq7q078o1t9linaiif05p212gm1ziy2x3e3v8m4tvs5ssz6rp67q9q8obe9lsaais105yl12q11zsb2xco3vhw4u555t2f6rys7qji8olb9m29aj20068i12zw20242xmh3vrp4uey5tc76s8g7qt38ouu9mbrajbj05e1125g1z7p2ws23uxa4tkj5shr6re17pyn8o0f9lhgaiha05nw12fc1zhj2x1t3v6y4tu45srb6rnl7q898oa39lr6air505xt12pb1zri2xbp3vgr4u3u5t0z6rx97qhx8ojq9m0raj0m067912yr20102xla3vqe4udj5tar6s727qrs8otm9manajah05d3124l1z6w2wra3uwg4tjk5sgo6rcu7pxg8nz89lgaaig705mv12ef1zgq2x133v694ttb5sqd6rmi7q728o8v9lpyaipw05wk12o01zq82xai3vfn4u2t5t016rwb7qh08oiu9lzxaizu066h12xx20042xkf3vpk4ucs5ta06s697qqt8osj9m9iaj9d05c1123j1z5t2wq53uvb4tih5sfo6rbx7pwj8nya9lf8aif305lr12d91zfj2wzt3v4w4ts05sp76rli7q688o829lp4aip005vn12n41zpb2x9k3ven4u1q5syv6rv67qfw8ohr9lysaiym065512wj1zyp2xiy3vo34ub95t8h6s4u7qpm8orj9m8maj8g05az122c1z4g2woq3utv4th05se76rag7pv58nx19le5aie405ks12c81zec2wyi3v3j4tqk5snp6rjy7q4n8o6j9lnpainp05ud12ls1znu2x7w3vcu4tzv5sx36rth7qec8ogc9lxiaixg064312vj1zxn2xhr3vmq4u9r5t6x6s387qo08opw9m71aj6y059m12131z3a2wni3usi4tfh5scj6r8s7pti8nvf9lcmaicl05j912aq1zcv2wx13v1z4toy5sm06ria7q318o529lmbaime05t412kk1zmo2x6t3vbr4tyq5svt6rs17qcr8oep9lvwaivw062l12u01zw42xg93vl94u8a5t5g6s1r7qmi8oof9m5laj5k058911zp1z1v2wm13ur24te35sb86r7i7ps88nu49lbaaiba05i0129j1zbq2wvw3v0u4tnt5skv6rh47q1v8o3t9ll0aikz05rm12j11zl42x583va64tx65sud6rqs7qbp8odr9lv0aiuy061j12sw1zuy2xf23vk24u755t4c6s0p7qli8onj9m4raj4q057c11yq1z0s2wkw3upv4tcx5sa16r6c7pr58nt59lafaiah05h6128l1zal2wul3uzf4tmd5sji6rfw7q0s8o2w9lk8aike05r512il1zkm2x4l3v9d4tw95std6rpq7qam8oco9ltyaitz060p12s41zu72xe83vj24u5z5t326rzf7qkb8ome9m3oaj3p056d11xt1yzw2wk03uox4tbu5s8v6r547ppy8ns19l9dai9h05g8127o1z9s2wtu3uyp4tll5sik6rer7pzj8o1l9liyaij205ps12h51zj52x343v7y4tuw5ss06roc7q988obd9lspaist05zj12qw1zsw2xcv3vhq4u4q5t1v6ry87qj18ol19m2baj2d055311wj1yyl2wim3unh4tae5s7h6r3r7pol8nql9l7uai7x05en12631z852ws33uwv4tjp5sgr6rd57py38o099lhnaihr05og12fu1zhu2x1t3v6k4ttf5sqi6rmv7q7t8o9z9lrcaire05y112pc1zrb2xba3vg34u305t036rwg7qhe8ojl9m0zaj12053q11v21yx02wgy3ulr4t8n5s5p6r217pmy8np49l6kai6s05dl12501z6y2wqu3uvk4tid5sfe6rbp7pwl8nyq9lg6aige05n712el1zgi2x0c3v4z4trr5sou6rl97q6a8o8j9lpzaiq505ww12oa1zq92xa63vew4u1q5syt6rv77qg58oic9lzqaizv052m11u11yw32wg23uku4t7n5s4n6r0w7pls8nny9l5eai5l05cc123r1z5q2wpn3uub4th35se36rae7pvd8nxo9lf7aifg05m912dm1zfk2wzf3v454tqy5so06rkd7q5c8o7j9lozaip505vw12na1zp82x943vdu4u0p5sxr6ru57qf38oh99lyoaiyt051k11sy1yux2wet3ujj4t6d5s3f6qzs7pkr8nmy9l4eai4l05bd122s1z4s2wop3utd4tg55sd66r9j7pui8nwr9le8aiee05l312ce1zea2wy33v2r4tpi5sml6rj17q458o6i9lo0aio605uu12m31znx2x7q3vcf4tza5swe6rsu7qdw8og79lxqaixy050n11rz1ytu2wdn3uib4t545s256qyi7pjh8nlr9l3bai3l05ae121r1z3k2wn83urq4tee5sbe6r7t7psw8nva9lcxaida05k512bj1zdc2wx13v1j4to65sl76rhn7q2r8o549lmoaimx05tp12l31zmz2x6q3vba4txy5suw6rr97qcb8oeo9lw8aiwh04z911qm1ysj2wcd3ugx4t3l5s0h6qws7phs8nk59l1sai25058z120e1z2b2wm43uqp4tdc5sa96r6j7prh8ntt9lbgaibt05im129y1zbs2wvh3v014tmq5sjp6rg37q148o3h9ll3aile05s712jj1zld2x533v9o4twg5sti6rpx7qay8od99luraiv1";
  var LUNAR_FROM = 1929, LUNAR_TO = 2027;
  var LUNAR_STR = "0,2vm,1929-02-10|6,2li,1930-01-30|0,10n,1931-02-17|0,21j,1932-02-06|5,3p2,1933-01-26|0,256,1934-02-14|0,1ck,1935-02-04|3,2w9,1936-01-24|0,1ft,1937-02-11|7,4gj,1938-01-31|0,237,1939-02-19|0,10r,1940-02-08|6,21n,1941-01-27|0,1v1,1942-02-15|0,296,1943-02-05|4,5ec,1944-01-26|0,2as,1945-02-13|0,289,1946-02-02|2,58z,1947-01-22|0,239,1948-02-10|7,46j,1949-01-29|0,10t,1950-02-17|0,23x,1951-02-06|5,48a,1952-01-27|0,2pe,1953-02-14|0,2p0,1954-02-04|3,5s9,1955-01-24|0,2mi,1956-02-12|8,591,1957-01-31|0,23a,1958-02-19|0,11y,1959-02-08|6,245,1960-01-28|0,251,1961-02-15|0,1ci,1962-02-05|4,2w5,1963-01-25|0,2w5,1964-02-13|0,2tm,1965-02-02|3,2hi,1966-01-22|0,23f,1967-02-09|7,47q,1968-01-30|0,12i,1969-02-17|0,28p,1970-02-06|5,4lu,1971-01-27|0,1g2,1972-02-15|0,1et,1973-02-03|4,4ej,1974-01-23|0,217,1975-02-11|8,3or,1976-01-31|0,0j1,1977-02-18|0,12j,1978-02-07|6,295,1979-01-28|0,2p5,1980-02-16|0,2oi,1981-02-05|4,5d1,1982-01-25|0,2lh,1983-02-13|10,571,1984-02-02|0,21i,1985-02-20|0,0ja,1986-02-09|6,4a5,1987-01-29|0,1ck,1988-02-18|0,2p5,1989-02-06|5,5ua,1990-01-27|0,2vm,1991-02-15|0,2li,1992-02-04|3,21i,1993-01-23|0,21j,1994-02-10|8,3p2,1995-01-31|0,28q,1996-02-19|0,1ck,1997-02-08|5,2x5,1998-01-28|0,1ft,1999-02-16|0,1ar,2000-02-05|4,46f,2001-01-24|0,10r,2002-02-12|0,21n,2003-02-01|2,47u,2004-01-22|0,0oa,2005-02-09|7,5ed,2006-01-29|0,2as,2007-02-18|0,289,2008-02-07|5,58z,2009-01-26|0,239,2010-02-14|0,10t,2011-02-03|3,21p,2012-01-23|0,23x,2013-02-10|9,4a2,2014-01-31|0,15e,2015-02-19|0,2p1,2016-02-08|5,5sa,2017-01-28|0,2mi,2018-02-16|0,239,2019-02-05|4,46l,2020-01-25|0,11y,2021-02-12|0,245,2022-02-01|2,4a2,2023-01-22|0,1ci,2024-02-10|6,2w5,2025-01-29|0,2w5,2026-02-17|0,2tm,2027-02-07";

  var JIE_NAME = ["소한", "입춘", "경칩", "청명", "입하", "망종", "소서", "입추", "백로", "한로", "입동", "대설"];
  var JIE_BRANCH = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0]; // 丑 寅 卯 辰 巳 午 未 申 酉 戌 亥 子
  var JIE_HANJA = ["小寒", "立春", "驚蟄", "淸明", "立夏", "芒種", "小暑", "立秋", "白露", "寒露", "立冬", "大雪"];

  /* ══════════════ 3. 날짜 유틸 ══════════════ */
  function mod(n, m) { return ((n % m) + m) % m; }
  function hasBatchim(str) {
    if (!str) return null;
    var c = str.charCodeAt(str.length - 1);
    if (c < 0xac00 || c > 0xd7a3) return null;
    return (c - 0xac00) % 28 !== 0;
  }
  function josa(str, a, b) {
    var v = hasBatchim(str);
    if (v === null) return str + a + "(" + b + ")";
    return str + (v ? a : b);
  }
  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  function dayNum(y, m, d) { return Math.round(Date.UTC(y, m - 1, d) / 86400000); }
  function fromDayNum(dn) {
    var dt = new Date(dn * 86400000);
    return { y: dt.getUTCFullYear(), m: dt.getUTCMonth() + 1, d: dt.getUTCDate() };
  }
  function daysInSolarMonth(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }

  /* ══════════════ 4. 음양력 변환 (KARI) ══════════════ */
  var LUNAR_ROWS = (function () {
    var rows = LUNAR_STR.split("|"), out = [];
    for (var i = 0; i < rows.length; i++) {
      var p = rows[i].split(",");
      var y = LUNAR_FROM + i;
      var lp = parseInt(p[0], 10) || 0;
      var mask = parseInt(p[1], 36) || 0;
      var ny = p[2].split("-");
      var n = lp ? 13 : 12;
      var days = [];
      for (var k = 0; k < n; k++) days.push(((mask >> k) & 1) ? 30 : 29);
      out.push({ y: y, lp: lp, days: days, ny: { y: +ny[0], m: +ny[1], d: +ny[2] }, nyDN: dayNum(+ny[0], +ny[1], +ny[2]) });
    }
    return out;
  })();

  function lunarMonthSeq(row) {
    var seq = [];
    for (var m = 1; m <= 12; m++) {
      seq.push({ m: m, leap: false, days: row.days[seq.length] });
      if (row.lp === m) seq.push({ m: m, leap: true, days: row.days[seq.length] });
    }
    return seq;
  }
  function lunarLeapMonth(y) {
    var row = LUNAR_ROWS[y - LUNAR_FROM];
    return row ? row.lp : 0;
  }
  function lunarMonthDays(y, m, leap) {
    var row = LUNAR_ROWS[y - LUNAR_FROM];
    if (!row) return 0;
    var seq = lunarMonthSeq(row);
    for (var i = 0; i < seq.length; i++) {
      if (seq[i].m === m && seq[i].leap === !!leap) return seq[i].days;
    }
    return 0;
  }
  function solarToLunar(y, m, d) {
    var dn = dayNum(y, m, d), row = null;
    for (var i = LUNAR_ROWS.length - 1; i >= 0; i--) {
      if (dn >= LUNAR_ROWS[i].nyDN) { row = LUNAR_ROWS[i]; break; }
    }
    if (!row) return null;
    var idx = row.y - LUNAR_FROM;
    if (idx + 1 < LUNAR_ROWS.length && dn >= LUNAR_ROWS[idx + 1].nyDN) return null;
    var off = dn - row.nyDN;
    var seq = lunarMonthSeq(row);
    for (var k = 0; k < seq.length; k++) {
      if (off < seq[k].days) return { y: row.y, m: seq[k].m, d: off + 1, leap: seq[k].leap };
      off -= seq[k].days;
    }
    return null;
  }
  function lunarToSolar(y, m, d, leap) {
    var row = LUNAR_ROWS[y - LUNAR_FROM];
    if (!row) return null;
    var seq = lunarMonthSeq(row), off = 0, found = null;
    for (var i = 0; i < seq.length; i++) {
      if (seq[i].m === m && seq[i].leap === !!leap) { found = seq[i]; break; }
      off += seq[i].days;
    }
    if (!found || d < 1 || d > found.days) return null;
    var dn = row.nyDN + off + d - 1;
    return fromDayNum(dn);
  }

  /* ══════════════ 5. 절기 (KASI) ══════════════ */
  function termAbsMin(y, i) {
    // 절대 분: 1970-01-01 00:00(KST 벽시계)을 0으로 한 분. i: 0 소한 … 11 대설
    var idx = ((y - TERM_FROM) * 12 + i) * 4;
    var mins = parseInt(TERM_STR.substr(idx, 4), 36);
    return dayNum(y, 1, 1) * 1440 + mins;
  }
  function dtFromAbsMin(absMin) {
    var dn = Math.floor(absMin / 1440);
    var rem = absMin - dn * 1440;
    var d = fromDayNum(dn);
    return { y: d.y, m: d.m, d: d.d, h: Math.floor(rem / 60), min: rem % 60 };
  }
  function fmtAbsMin(absMin) {
    var t = dtFromAbsMin(absMin);
    return t.m + "월 " + t.d + "일 " + pad2(t.h) + ":" + pad2(t.min);
  }
  function fmtDateAbsMin(absMin) {
    var t = dtFromAbsMin(absMin);
    return t.y + "." + t.m + "." + t.d + " " + pad2(t.h) + ":" + pad2(t.min);
  }
  function fmtTerm(absMin) {
    var t = dtFromAbsMin(absMin);
    return t.m + "/" + t.d + " " + pad2(t.h) + ":" + pad2(t.min);
  }
  var ALL_TERMS = (function () {
    var arr = [];
    for (var y = TERM_FROM; y <= TERM_TO; y++) for (var i = 0; i < 12; i++) arr.push(termAbsMin(y, i));
    return arr;
  })();

  /* ══════════════ 6. 지장간·십신·12운성·신살 테이블 ══════════════ */
  // 지장간: 초기 → 중기 → 정기
  var HIDDEN = [
    [8, 9],        // 子 壬癸
    [9, 7, 5],     // 丑 癸辛己
    [4, 2, 0],     // 寅 戊丙甲
    [0, 1],        // 卯 甲乙
    [1, 9, 4],     // 辰 乙癸戊
    [4, 6, 2],     // 巳 戊庚丙
    [2, 5, 3],     // 午 丙己丁
    [3, 1, 5],     // 未 丁乙己
    [4, 8, 6],     // 申 戊壬庚
    [6, 7],        // 酉 庚辛
    [7, 3, 4],     // 戌 辛丁戊
    [4, 0, 8]      // 亥 戊甲壬
  ];
  var HIDDEN_DAYS = [
    [10, 20], [9, 3, 18], [7, 7, 16], [10, 20], [9, 3, 18], [5, 9, 16],
    [10, 9, 11], [9, 3, 18], [7, 7, 16], [10, 20], [9, 3, 18], [7, 7, 16]
  ];
  var BRANCH_MAIN = [9, 5, 0, 1, 4, 2, 3, 5, 6, 7, 4, 8];

  var UNSEONG_START = [11, 6, 2, 9, 2, 9, 5, 0, 8, 3]; // 장생 지지: 甲亥 乙午 丙寅 丁酉 戊寅 己酉 庚巳 辛子 壬申 癸卯
  var UNSEONG_NAMES = ["장생", "목욕", "관대", "임관", "제왕", "쇠", "병", "사", "묘", "절", "태", "양"];

  // 12신살 (년지·일지 삼합 기준)
  var SAL_NAMES = ["겁살", "재살", "천살", "지살", "년살", "월살", "망신살", "장성살", "반안살", "역마살", "육해살", "화개살"];
  var SAL_GROUP = [1, 2, 3, 3, 1, 2, 0, 3, 1, 2, 0, 3]; // 지지 → 삼합 그룹(0 寅午戌, 1 申子辰, 2 巳酉丑, 3 亥卯未)
  var SAL_START = [11, 5, 2, 8]; // 그룹별 겁살 시작 지지: 亥, 巳, 寅, 申
  var SAL_NORMALIZE = { "년살": "도화살" };

  var CHEONEUL = [[1, 7], [0, 8], [11, 9], [11, 9], [1, 7], [0, 8], [1, 7], [2, 6], [3, 5], [3, 5]];
  var MUNCHANG = [5, 6, 8, 9, 8, 9, 11, 0, 2, 3];
  var HAGDANG = [11, 6, 2, 9, 2, 9, 5, 0, 8, 3];
  var HONGYEOM = [6, 6, 2, 7, 4, 4, 10, 9, 0, 8];
  var YANGIN = [3, -1, 6, -1, 6, -1, 9, -1, 0, -1];
  var GWEIGANG_DAYS = [[6, 4], [6, 10], [8, 4], [4, 10]];            // 庚辰 庚戌 壬辰 戊戌
  var BAEKHO_DAYS = [[0, 4], [1, 7], [2, 10], [3, 1], [4, 4], [8, 10], [9, 1]]; // 甲辰 乙未 丙戌 丁丑 戊辰 壬戌 癸丑

  var SHINSAL_META = [
    { key: "천을귀인", tag: "귀인·길성", desc: "어려울 때 손을 내밀어 주는 귀한 사람이 따른다고 보는 대표 길성." },
    { key: "문창귀인", tag: "귀인·길성", desc: "공부·글쓰기·시험·표현에 재능이 있다고 보는 길성." },
    { key: "학당귀인", tag: "귀인·길성", desc: "배움과 집중력, 자격운을 뒷받침해 주는 귀인." },
    { key: "도화살", tag: "매력", desc: "사람을 끄는 매력과 인기의 별. 표현력이 좋고 분위기를 밝히는 힘이 있어요." },
    { key: "홍염살", tag: "매력", desc: "타고난 매력과 친화력으로 시선을 끄는 별." },
    { key: "역마살", tag: "활동", desc: "움직임과 변화를 즐기는 별. 여행·이동·새 도전에서 기회를 찾아요." },
    { key: "화개살", tag: "예술", desc: "예술·철학처럼 깊이 파고드는 별. 혼자만의 시간에서 영감을 얻어요." },
    { key: "장성살", tag: "리더", desc: "리더십과 추진력이 살아 있는 별. 무리 가운데 중심을 잡아요." },
    { key: "반안살", tag: "성장", desc: "승진과 안정, 한 계단 성장을 돕는 별." },
    { key: "겁살", tag: "주의", desc: "갑작스러운 변화와 지출이 생기기 쉬운 자리 — 큰 결정은 한 번 더 확인해요." },
    { key: "재살", tag: "주의", desc: "작은 다툼과 말실수가 생기기 쉬운 자리 — 말을 아끼면 지켜져요." },
    { key: "망신살", tag: "주의", desc: "체면이 오르내리는 자리 — 서두르지 않고 차분히 움직이면 괜찮아요." },
    { key: "괴강살", tag: "카리스마", desc: "카리스마와 결단력이 강한 별. 큰일을 맡아도 흔들리지 않는 기운이에요." },
    { key: "백호대살", tag: "돌파력", desc: "강한 에너지와 돌파력이 돋보이는 별. 추진력이 좋은 만큼 속도 조절도 함께요." },
    { key: "양인살", tag: "승부욕", desc: "추진력과 승부욕, 강한 의지를 가진 별." }
  ];

  /* ══════════════ 7. 핵심 계산 함수 ══════════════ */
  function tenGodOf(dayStem, other) {
    var de = EL_CYCLE.indexOf(STEM_EL[dayStem]);
    var oe = EL_CYCLE.indexOf(STEM_EL[other]);
    var diff = mod(oe - de, 5);
    var same = (dayStem % 2 === other % 2);
    if (diff === 0) return same ? "비견" : "겁재";
    if (diff === 1) return same ? "식신" : "상관";
    if (diff === 2) return same ? "편재" : "정재";
    if (diff === 3) return same ? "편관" : "정관";
    return same ? "편인" : "정인";
  }
  function godGroup(g) {
    if (g === "비견" || g === "겁재") return "비겁";
    if (g === "식신" || g === "상관") return "식상";
    if (g === "편재" || g === "정재") return "재성";
    if (g === "편관" || g === "정관") return "관성";
    return "인성";
  }
  function unseong(dayStem, branch) {
    var start = UNSEONG_START[dayStem];
    var stage = (dayStem % 2 === 0) ? mod(branch - start, 12) : mod(start - branch, 12);
    return UNSEONG_NAMES[stage];
  }
  function shinsal12(baseBranch, targetBranch) {
    var g = SAL_GROUP[baseBranch];
    return SAL_NAMES[mod(targetBranch - SAL_START[g], 12)];
  }
  function sexIdx(stem, branch) {
    for (var i = 0; i < 60; i++) if (i % 10 === stem && i % 12 === branch) return i;
    return 0;
  }
  function gongmangBranches(dayIdx) {
    var xun = Math.floor(dayIdx / 10);
    return [mod(10 - 2 * xun, 12), mod(11 - 2 * xun, 12)];
  }
  function isYangStem(s) { return s % 2 === 0; }

  /* 위치별 가중치 (신강도·오행 가중) */
  var POS_WEIGHT = {
    year: { stem: 0.8, branch: 1.0, label: "년주" },
    month: { stem: 1.2, branch: 2.4, label: "월주" },
    day: { stem: 1.0, branch: 1.6, label: "일주" },
    hour: { stem: 0.8, branch: 1.0, label: "시주" }
  };

  function computeElementData(pil, dayStem) {
    var count = { "목": 0, "화": 0, "토": 0, "금": 0, "수": 0 };
    var weighted = { "목": 0, "화": 0, "토": 0, "금": 0, "수": 0 };
    var groups = { "비겁": 0, "식상": 0, "재성": 0, "관성": 0, "인성": 0 };
    var godTotals = {};
    TEN_GOD_ORDER.forEach(function (g) { godTotals[g] = 0; });
    pil.forEach(function (p) {
      var w = POS_WEIGHT[p.key];
      var sEl = STEM_EL[p.stem];
      count[sEl] += 1;
      count[BRANCH_EL[p.branch]] += 1;
      var sGod = (p.key === "day") ? "비견" : tenGodOf(dayStem, p.stem);
      weighted[sEl] += w.stem;
      groups[godGroup(sGod)] += w.stem;
      godTotals[sGod] += w.stem;
      var hs = HIDDEN[p.branch], ds = HIDDEN_DAYS[p.branch];
      for (var i = 0; i < hs.length; i++) {
        var frac = ds[i] / 30;
        var hGod = tenGodOf(dayStem, hs[i]);
        weighted[STEM_EL[hs[i]]] += w.branch * frac;
        groups[godGroup(hGod)] += w.branch * frac;
        godTotals[hGod] += w.branch * frac;
      }
    });
    var total = 0;
    EL_CYCLE.forEach(function (e) { total += weighted[e]; });
    var pct = {}, share = {};
    EL_CYCLE.forEach(function (e) { pct[e] = Math.round(weighted[e] / total * 1000) / 10; share[e] = weighted[e] / total; });
    var missing = [], strong = [];
    EL_CYCLE.forEach(function (e) {
      if (share[e] < 0.09) missing.push(e);
      if (share[e] >= 0.27) strong.push(e);
    });
    var strongest = EL_CYCLE[0];
    EL_CYCLE.forEach(function (e) { if (weighted[e] > weighted[strongest]) strongest = e; });
    var weakest = EL_CYCLE[0];
    EL_CYCLE.forEach(function (e) { if (weighted[e] < weighted[weakest]) weakest = e; });
    return { count: count, weighted: weighted, pct: pct, share: share, total: total, groups: groups, godTotals: godTotals, missing: missing, strong: strong, strongest: strongest, weakest: weakest };
  }

  function strengthFromGroups(groups) {
    var self = groups["비겁"] + groups["인성"];
    var other = groups["식상"] + groups["재성"] + groups["관성"];
    var index = Math.round(self / (self + other) * 100);
    var label = index >= 56 ? "신강" : (index >= 44 ? "중화" : "신약");
    return { index: index, label: label, self: self, other: other };
  }

  function computeGyeokguk(pil, dayStem) {
    var mb = pil[1].branch;
    var hs = HIDDEN[mb];
    var roles = hs.length === 2 ? ["초기", "정기"] : ["초기", "중기", "정기"];
    var visible = [pil[0].stem, pil[1].stem];
    if (pil[3]) visible.push(pil[3].stem);
    var chosen = null, roleIdx = -1;
    for (var i = hs.length - 1; i >= 0; i--) {
      if (visible.indexOf(hs[i]) !== -1) { chosen = hs[i]; roleIdx = i; break; }
    }
    var exposed = chosen !== null;
    if (!exposed) { chosen = hs[hs.length - 1]; roleIdx = hs.length - 1; }
    var god = tenGodOf(dayStem, chosen);
    var name;
    if (god === "비견") name = "건록격";
    else if (god === "겁재") name = "양인격";
    else name = god + "격";
    var krCh = STEMS_KR[chosen];
    var bbCh = hasBatchim(krCh) === true;
    var basis = "월지 " + BRANCHES[mb] + "의 " + roles[roleIdx] + " " + STEMS[chosen] + "(" + krCh + ")" + (exposed ? (bbCh ? "이" : "가") + " 천간에 투출" : (bbCh ? "을" : "를") + " 취함") + " → " + god + " · " + name;
    return { name: name, tenGod: god, stem: chosen, branch: mb, exposed: exposed, basis: basis };
  }

  function computeYongsin(el, strength, pil, dayStem) {
    var de = STEM_EL[dayStem], di = EL_CYCLE.indexOf(de);
    var elIn = EL_CYCLE[mod(di - 1, 5)];   // 인성(나를 생)
    var elOut = EL_CYCLE[mod(di + 1, 5)];  // 식상(내가 생)
    var elRe = EL_CYCLE[mod(di + 2, 5)];   // 재성(내가 극)
    var elGwan = EL_CYCLE[mod(di + 3, 5)]; // 관성(나를 극)
    var g = el.groups;
    var yong, hee, gi, kind, basis;
    if (strength.label === "신강") {
      if (g["관성"] < 0.9 && g["식상"] >= 0.9) {
        yong = elOut; hee = elRe; gi = elIn + "·" + de; kind = "설기";
        basis = "신강한 기운을 식상(" + elOut + ")으로 내보내 균형을 맞추는 용신. 희신 " + josa(elRe, "은", "는") + " 재물로 이어지는 통로, 기신은 " + elIn + "·" + de + "(인성·비겁)";
      } else {
        yong = elGwan; hee = elRe; gi = elIn + "·" + de; kind = "억제";
        basis = "신강한 기운을 관성(" + elGwan + ")으로 제어하는 용신. 희신 " + josa(elRe, "이", "가") + " 관성을 도와주고, 기신은 " + elIn + "·" + de + "(인성·비겁)";
      }
    } else if (strength.label === "신약") {
      yong = elIn; hee = de; gi = elRe + "·" + elGwan; kind = "보강";
      basis = "신약한 기운을 인성(" + elIn + ")으로 채우는 용신. 희신 " + de + "(비겁)" + josa(de, "이", "가") + " 힘을 보태고, 기신은 " + elRe + "·" + elGwan + "(재성·관성)";
    } else {
      yong = el.weakest;
      hee = EL_CYCLE[mod(EL_CYCLE.indexOf(yong) - 1, 5)];
      gi = el.strongest;
      kind = "중화 보완";
      basis = "중화 사주라 가장 약한 오행 " + josa(yong, "을", "를") + " 보완하는 용신. 희신 " + josa(hee, "이", "가") + " 용신을 생해 주고, 기신은 가장 강한 " + gi;
    }
    var johu = "";
    var mb = pil[1].branch;
    if ([11, 0, 1].indexOf(mb) !== -1 && el.share["화"] < 0.12) johu = "겨울(한랭) 출생 — 조후로 火의 따뜻함이 보태지면 더 좋아요.";
    else if ([5, 6, 7].indexOf(mb) !== -1 && el.share["수"] < 0.12) johu = "여름(조열) 출생 — 조후로 水의 시원함이 보태지면 더 좋아요.";
    return { yong: yong, hee: hee, gi: gi, kind: kind, basis: basis, johu: johu };
  }

  /* ══════════════ 8. 대운 · 세운 · 월운 ══════════════ */
  function computeDaeun(birthAbs, solarYear, monthIdx60, yearStem, gender, dayStem) {
    var yangYear = isYangStem(yearStem);
    var forward = (gender === "M") ? yangYear : !yangYear;
    var nextTerm = null, prevTerm = null;
    for (var i = 0; i < ALL_TERMS.length; i++) { if (ALL_TERMS[i] > birthAbs) { nextTerm = ALL_TERMS[i]; break; } }
    for (var j = ALL_TERMS.length - 1; j >= 0; j--) { if (ALL_TERMS[j] <= birthAbs) { prevTerm = ALL_TERMS[j]; break; } }
    var target = forward ? nextTerm : prevTerm;
    if (target === null) target = birthAbs;
    var diffDays = Math.abs(target - birthAbs) / 1440;
    var years = Math.floor(diffDays / 3);
    var months = Math.floor((diffDays / 3 - years) * 12);
    var daeunSu = Math.round(diffDays / 3);
    var startYear = solarYear + years + (years > 0 ? 0 : (months >= 6 ? 1 : 0));
    var list = [];
    for (var k = 0; k < 8; k++) {
      var idx = mod(monthIdx60 + (forward ? (k + 1) : -(k + 1)), 60);
      var st = idx % 10, br = idx % 12;
      list.push({
        order: k + 1,
        stem: st, branch: br,
        ganji: STEMS[st] + BRANCHES[br], ganjiKr: STEMS_KR[st] + BRANCHES_KR[br],
        startAge: years + k * 10, endAge: years + k * 10 + 9,
        startYear: startYear + k * 10, endYear: startYear + k * 10 + 9,
        tenGod: tenGodOf(dayStem, st),
        unseong: unseong(dayStem, br),
        el: STEM_EL[st]
      });
    }
    var currentIndex = -1;
    for (var c = 0; c < list.length; c++) {
      if (YEAR_2027 >= list[c].startYear && YEAR_2027 <= list[c].endYear) { currentIndex = c; break; }
    }
    return {
      forward: forward, years: years, months: months, daeunSu: daeunSu,
      startAgeText: "만 " + years + "세" + (months > 0 ? " " + months + "개월" : ""),
      startYear: startYear, diffDays: Math.round(diffDays * 10) / 10,
      basis: (forward ? "순행" : "역행") + " · " + (forward ? "다음" : "이전") + " 절입까지 " + Math.round(diffDays * 10) / 10 + "일 → 대운수 " + daeunSu,
      list: list, currentIndex: currentIndex, currentYear: YEAR_2027
    };
  }

  /* 지지 관계 계산 */
  var YUKHAP = [1, 0, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2]; // index: 지지 → 육합 지지
  var HYUNG_PAIRS = [[2, 5], [5, 8], [2, 8], [1, 10], [10, 7], [1, 7], [0, 3]];
  var PA_PAIRS = [[0, 9], [3, 6], [4, 1], [7, 10], [2, 11], [5, 8]];
  var HAE_PAIRS = [[0, 7], [1, 6], [2, 5], [3, 4], [8, 11], [9, 10]];
  var WONJIN_PAIRS = [[0, 7], [1, 6], [2, 9], [3, 8], [4, 11], [5, 10]];
  var SAMHAP_GROUPS = [
    { el: "수", members: [8, 0, 4], hanja: "水" },
    { el: "목", members: [11, 3, 7], hanja: "木" },
    { el: "화", members: [2, 6, 10], hanja: "火" },
    { el: "금", members: [5, 9, 1], hanja: "金" }
  ];
  var BANGHAP_GROUPS = [
    { el: "목", members: [2, 3, 4], hanja: "木" },
    { el: "화", members: [5, 6, 7], hanja: "火" },
    { el: "금", members: [8, 9, 10], hanja: "金" },
    { el: "수", members: [11, 0, 1], hanja: "水" }
  ];
  function pairIn(list, a, b) {
    for (var i = 0; i < list.length; i++) {
      if ((list[i][0] === a && list[i][1] === b) || (list[i][0] === b && list[i][1] === a)) return true;
    }
    return false;
  }
  function isYukhap(a, b) { return YUKHAP[a] === b; }
  function isClash(a, b) { return mod(a - b, 12) === 6; }
  function isHyung(a, b) {
    if (a === b && [4, 6, 9, 11].indexOf(a) !== -1) return true; // 자형 辰午酉亥
    return pairIn(HYUNG_PAIRS, a, b);
  }
  function isPa(a, b) { return pairIn(PA_PAIRS, a, b); }
  function isHae(a, b) { return pairIn(HAE_PAIRS, a, b); }
  function isWonjin(a, b) { return pairIn(WONJIN_PAIRS, a, b); }
  function sameSamhapGroup(a, b) { return a !== b && SAL_GROUP[a] === SAL_GROUP[b]; }

  /* 한 지지와 원국 지지들 사이의 관계 요약 (세운·월운 문구용) */
  function branchRelToNatal(target, pil) {
    var labelOf = { year: "년지", month: "월지", day: "일지", hour: "시지" };
    var out = [];
    pil.forEach(function (p) {
      var b = p.branch;
      if (b === target) return;
      var bw = josa(BRANCHES_KR[b], "과", "와");
      if (isYukhap(target, b)) out.push(labelOf[p.key] + " " + bw + " 육합");
      else if (isClash(target, b)) out.push(labelOf[p.key] + " " + bw + " 충");
      else if (isHyung(target, b)) out.push(labelOf[p.key] + " " + bw + " 형");
      else if (isWonjin(target, b)) out.push(labelOf[p.key] + " " + bw + " 원진");
      else if (isHae(target, b)) out.push(labelOf[p.key] + " " + bw + " 해");
      else if (isPa(target, b)) out.push(labelOf[p.key] + " " + bw + " 파");
    });
    // 삼합/반합 (원국에 두 글자 이상 있을 때)
    SAMHAP_GROUPS.forEach(function (g) {
      if (g.members.indexOf(target) === -1) return;
      var others = [];
      pil.forEach(function (p) {
        if (g.members.indexOf(p.branch) !== -1 && p.branch !== target && others.indexOf(p.branch) === -1) others.push(p.branch);
      });
      if (others.length >= 2) out.push("원국과 " + g.hanja + " 삼합 완성");
      else if (others.length === 1) out.push("원국 " + josa(BRANCHES_KR[others[0]], "과", "와") + " " + g.hanja + " 반합");
    });
    return out;
  }

  function computeSeun2027(pil, dayStem) {
    var idx = mod(YEAR_2027 - 1984, 60); // 43 → 丁未
    var stem = idx % 10, branch = idx % 12;
    var stemGod = tenGodOf(dayStem, stem);
    var branchGod = tenGodOf(dayStem, BRANCH_MAIN[branch]);
    var rels = branchRelToNatal(branch, pil);
    return {
      year: YEAR_2027,
      stem: stem, branch: branch,
      ganji: STEMS[stem] + BRANCHES[branch], ganjiKr: STEMS_KR[stem] + BRANCHES_KR[branch],
      stemGod: stemGod, branchGod: branchGod,
      stemEl: STEM_EL[stem], branchEl: BRANCH_EL[branch],
      relations: rels
    };
  }

  function computeMonthly2027(pil, dayStem) {
    var out = [];
    for (var m = 1; m <= 12; m++) {
      var jieIdx = m - 1; // 1월 소한(丑月) … 12월 대설(子月)
      var sajuYearAtTerm = (jieIdx === 0) ? 2026 : 2027;
      var yIdx = mod(sajuYearAtTerm - 1984, 60);
      var ys = yIdx % 10;
      var tiger = (mod(ys, 5) * 2 + 2) % 10;
      var branch = JIE_BRANCH[jieIdx];
      var stem = mod(tiger + mod(branch - 2, 12), 10);
      var startAbs = termAbsMin(2027, jieIdx);
      var endAbs = (jieIdx < 11) ? termAbsMin(2027, jieIdx + 1) : termAbsMin(2028, 0);
      var stemGod = tenGodOf(dayStem, stem);
      var branchGod = tenGodOf(dayStem, BRANCH_MAIN[branch]);
      var rels = branchRelToNatal(branch, pil);
      // 세운 지지 未와의 관계
      var toSeun = "";
      if (branch !== 7) {
        if (isYukhap(branch, 7)) toSeun = "세운 未와 육합";
        else if (isClash(branch, 7)) toSeun = "세운 未와 충";
        else if (isHyung(branch, 7)) toSeun = "세운 未와 형";
        else if (isWonjin(branch, 7)) toSeun = "세운 未와 원진";
        else if (isHae(branch, 7)) toSeun = "세운 未와 해";
        else if (isPa(branch, 7)) toSeun = "세운 未와 파";
        else if (sameSamhapGroup(branch, 7)) toSeun = "세운 未와 " + (SAL_GROUP[branch] === 3 ? "木" : "") + " 반합";
      }
      out.push({
        month: m,
        ganji: STEMS[stem] + BRANCHES[branch], ganjiKr: STEMS_KR[stem] + BRANCHES_KR[branch],
        stem: stem, branch: branch,
        stemGod: stemGod, branchGod: branchGod,
        startAbs: startAbs, endAbs: endAbs,
        period: fmtTerm(startAbs) + " ~ " + fmtTerm(endAbs),
        relations: rels, toSeun: toSeun,
        tone: MONTH_TONE[stemGod] || "calm"
      });
    }
    return out;
  }

  /* ══════════════ 9. 신살·원국 정리 ══════════════ */
  function enrichPillars(pil, dayStem, dayIdx) {
    var gm = gongmangBranches(dayIdx);
    var yBranch = pil[0].branch, dBranch = pil[2].branch;
    var out = pil.map(function (p, idx) {
      var hs = HIDDEN[p.branch], ds = HIDDEN_DAYS[p.branch];
      var roles = hs.length === 2 ? ["초기", "정기"] : ["초기", "중기", "정기"];
      var hidden = hs.map(function (h, i) {
        return {
          stem: h, hanja: STEMS[h], kr: STEMS_KR[h], el: STEM_EL[h],
          god: (p.key === "day" && i === hs.length - 1) ? "일간" : tenGodOf(dayStem, h),
          role: roles[i], days: ds[i]
        };
      });
      var stemGod = (p.key === "day") ? "일간" : tenGodOf(dayStem, p.stem);
      var mainGod = (p.key === "day") ? tenGodOf(dayStem, BRANCH_MAIN[p.branch]) : tenGodOf(dayStem, BRANCH_MAIN[p.branch]);
      return {
        key: p.key, label: POS_WEIGHT[p.key].label,
        stem: p.stem, branch: p.branch,
        stemHanja: STEMS[p.stem], branchHanja: BRANCHES[p.branch],
        stemKr: STEMS_KR[p.stem], branchKr: BRANCHES_KR[p.branch],
        ganji: STEMS[p.stem] + BRANCHES[p.branch], ganjiKr: STEMS_KR[p.stem] + BRANCHES_KR[p.branch],
        stemEl: STEM_EL[p.stem], branchEl: BRANCH_EL[p.branch],
        stemHanjaEl: EL_HANJA[STEM_EL[p.stem]], branchHanjaEl: EL_HANJA[BRANCH_EL[p.branch]],
        stemYang: isYangStem(p.stem), branchYang: p.branch % 2 === 0,
        stemGod: stemGod, mainGod: mainGod,
        hidden: hidden,
        unseong: unseong(dayStem, p.branch),
        shinsal12Year: SAL_NORMALIZE[shinsal12(yBranch, p.branch)] || shinsal12(yBranch, p.branch),
        shinsal12Day: SAL_NORMALIZE[shinsal12(dBranch, p.branch)] || shinsal12(dBranch, p.branch),
        gongmang: gm.indexOf(p.branch) !== -1,
        sinsalList: []
      };
    });
    // 살·귀인 hit 집계 (년지 기준 + 일지 기준)
    var hits = {};
    function addHit(name, label) { (hits[name] = hits[name] || []).push(label); }
    out.forEach(function (p) {
      var lab = p.label + " " + p.branchHanja;
      if (CHEONEUL[dayStem].indexOf(p.branch) !== -1) addHit("천을귀인", lab);
      if (MUNCHANG[dayStem] === p.branch) addHit("문창귀인", lab);
      if (HAGDANG[dayStem] === p.branch) addHit("학당귀인", lab);
      if (HONGYEOM[dayStem] === p.branch) addHit("홍염살", lab);
      if (YANGIN[dayStem] === p.branch) addHit("양인살", lab);
      [["년지", yBranch], ["일지", dBranch]].forEach(function (base) {
        var nm = SAL_NORMALIZE[shinsal12(base[1], p.branch)] || shinsal12(base[1], p.branch);
        if (["도화살", "역마살", "화개살", "장성살", "반안살", "겁살", "재살", "망신살"].indexOf(nm) !== -1) {
          addHit(nm, lab + "(" + base[0] + " 기준)");
        }
      });
    });
    var dayP = out[2];
    var dayLab = "일주 " + dayP.branchHanja;
    var isGweigang = GWEIGANG_DAYS.some(function (pr) { return pr[0] === dayP.stem && pr[1] === dayP.branch; });
    var isBaekho = BAEKHO_DAYS.some(function (pr) { return pr[0] === dayP.stem && pr[1] === dayP.branch; });
    if (isGweigang) addHit("괴강살", "일주 " + dayP.ganji);
    if (isBaekho) addHit("백호대살", "일주 " + dayP.ganji);
    var list = [];
    SHINSAL_META.forEach(function (m) {
      if (hits[m.key]) {
        list.push({ key: m.key, tag: m.tag, desc: m.desc, where: hits[m.key] });
      }
    });
    out.forEach(function (p) {
      var lab = p.label + " " + p.branchHanja;
      p.sinsalList = list.filter(function (it) {
        return it.where.some(function (w) { return w.indexOf(lab) === 0; });
      }).map(function (it) { return it.key; });
    });
    return { pillars: out, sinsal: list, gongmang: [BRANCHES[gm[0]], BRANCHES[gm[1]]], gongmangBranches: gm };
  }

  /* ══════════════ 10. 궁합 ══════════════ */
  function stemCombine(a, b) { return mod(a - b, 10) === 5; }
  function stemCombineEl(a, b) {
    // 甲己토 乙庚금 丙辛수 丁壬목 戊癸화
    var lo = Math.min(a, b);
    return ["토", "금", "수", "목", "화"][lo];
  }
  function stemClash(a, b) { return Math.abs(a - b) === 6; }
  function dayStemRelation(a, b) {
    var da = EL_CYCLE.indexOf(STEM_EL[a]), db = EL_CYCLE.indexOf(STEM_EL[b]);
    var diff = mod(db - da, 5);
    if (diff === 0) return { type: "같음", desc: "서로 같은 오행" };
    if (diff === 1) return { type: "상생", desc: "서로 다른 오행을 낳아 주는 관계" };
    if (diff === 4) return { type: "상생", desc: "서로 다른 오행을 낳아 주는 관계" };
    return { type: "상극", desc: "서로 다른 오행을 극하는 관계" };
  }

  var RELATIONS = {
    love: {
      key: "love", name: "연인", emoji: "💕",
      weights: { attr: 0.30, talk: 0.20, money: 0.12, trust: 0.18, last: 0.20 },
      badge: {
        hot: "천생연분! 놓치면 손해인 케미 💘",
        good: "서로 끌리는 게 보이는 달콤한 조합 🍓",
        mild: "알고 보면 맞춰갈 부분이 많은 조합 🌷",
        work: "서로 다른 매력이 커요 — 다름을 즐기면 한층 가까워져요 ✨"
      }
    },
    crush: {
      key: "crush", name: "썸", emoji: "💌",
      weights: { attr: 0.32, talk: 0.28, money: 0.08, trust: 0.16, last: 0.16 },
      badge: {
        hot: "눈빛만 봐도 통하는 설렘 폭발 조합 💓",
        good: "대화가 잘 통해 다음 단계로 가기 좋은 케미 💌",
        mild: "천천히 알아가면 매력이 보이는 조합 🫧",
        work: "아직은 평행선 — 서로 다른 점이 신선한 자극이 될 수 있어요 🌙"
      }
    },
    married: {
      key: "married", name: "부부", emoji: "💍",
      weights: { attr: 0.14, talk: 0.16, money: 0.22, trust: 0.22, last: 0.26 },
      badge: {
        hot: "오래 봐도 신기한 부부의 궁합, 복 받은 조합 💍",
        good: "서로 채워 주며 오래가는 든든한 조합 🏡",
        mild: "맞춰 갈수록 깊어지는 편안한 부부 조합 🌿",
        work: "다른 결이 살아 있는 조합 — 역할을 나누면 오히려 강해져요 🍂"
      }
    },
    friend: {
      key: "friend", name: "친구", emoji: "👯",
      weights: { attr: 0.10, talk: 0.30, money: 0.12, trust: 0.28, last: 0.20 },
      badge: {
        hot: "말 안 해도 통하는 찐친 케미 👯",
        good: "같이 있으면 웃음이 끊이지 않는 조합 🍒",
        mild: "알면 알수록 좋은 숨은 찐친 조합 🧸",
        work: "취향은 달라도 자극이 되는 조합 — 서로의 세계를 넓혀 줘요 🎨"
      }
    },
    biz: {
      key: "biz", name: "동업", emoji: "🤝",
      weights: { attr: 0.08, talk: 0.16, money: 0.34, trust: 0.26, last: 0.16 },
      badge: {
        hot: "서로의 빈 곳을 착착 채워 주는 황금 파트너 💼",
        good: "역할 분담이 잘 맞는 성장형 조합 📈",
        mild: "틀만 맞추면 시너지가 나는 조합 🔧",
        work: "방향 재확인이 필요한 조합 — 역할·지분을 글로 남기면 좋아요 📝"
      }
    }
  };
  var REL_ORDER = ["love", "crush", "married", "friend", "biz"];
  var COMPAT_AXES = [
    { key: "attr", name: "끌림·케미" },
    { key: "talk", name: "대화·소통" },
    { key: "money", name: "현실·금전" },
    { key: "trust", name: "신뢰·배려" },
    { key: "last", name: "장기 지속력" }
  ];

  function analyzeCompat(a, b, relKey) {
    var rel = RELATIONS[relKey] || RELATIONS.love;
    var as = a.pillars, bs = b.pillars;
    var aDay = as[2], bDay = bs[2];
    var matches = []; // {kind, icon, title, desc, tone:"good"|"warn"}
    var allStemCombine = 0, allStemClash = 0, allYukhap = 0, allClash = 0, allHyung = 0, allPa = 0, allHae = 0, allWonjin = 0;

    as.forEach(function (pa) {
      bs.forEach(function (pb) {
        if (stemCombine(pa.stem, pb.stem)) allStemCombine++;
        if (stemClash(pa.stem, pb.stem)) allStemClash++;
        if (isYukhap(pa.branch, pb.branch)) allYukhap++;
        if (isClash(pa.branch, pb.branch)) allClash++;
        if (isHyung(pa.branch, pb.branch)) allHyung++;
        if (isPa(pa.branch, pb.branch)) allPa++;
        if (isHae(pa.branch, pb.branch)) allHae++;
        if (isWonjin(pa.branch, pb.branch)) allWonjin++;
      });
    });

    var dayCombine = stemCombine(aDay.stem, bDay.stem);
    var dayStemClash = stemClash(aDay.stem, bDay.stem);
    var stemRel = dayStemRelation(aDay.stem, bDay.stem);
    var dayYukhap = isYukhap(aDay.branch, bDay.branch);
    var dayClash = isClash(aDay.branch, bDay.branch);
    var dayHyung = isHyung(aDay.branch, bDay.branch);
    var dayPa = isPa(aDay.branch, bDay.branch);
    var dayHae = isHae(aDay.branch, bDay.branch);
    var dayWonjin = isWonjin(aDay.branch, bDay.branch);

    // 일지 삼합/반합
    var daySamhap = null, daySamhapHanja = "";
    SAMHAP_GROUPS.forEach(function (g) {
      if (g.members.indexOf(aDay.branch) !== -1 && g.members.indexOf(bDay.branch) !== -1 && aDay.branch !== bDay.branch) {
        daySamhap = "반합"; daySamhapHanja = g.hanja;
      }
    });
    // 전체 기둥 합으로 삼합 완성되는지 (간단 판정)
    var allABranchSet = {};
    as.forEach(function (p) { allABranchSet[p.branch] = "A"; });
    bs.forEach(function (p) { allABranchSet[p.branch] = "B"; });

    // ── 사주 근거 카드용 매칭 ──
    if (dayCombine) {
      matches.push({ kind: "천간합", icon: "💞", tone: "good",
        title: aDay.stemHanja + "·" + bDay.stemHanja + " 천간합 (" + stemCombineEl(aDay.stem, bDay.stem) + "化)",
        desc: "두 사람의 일간이 천간합을 이뤄 자연스럽게 서로에게 끌리는 핵심 케미예요." });
    }
    if (dayStemClash) {
      matches.push({ kind: "천간충", icon: "⚡", tone: "warn",
        title: aDay.stemHanja + "·" + bDay.stemHanja + " 천간충",
        desc: "일간끼리 충을 이뤄 생각의 방향이 정반대일 때가 있어요. 솔직한 대화로 풀면 오히려 자극이 돼요." });
    }
    if (!dayCombine && !dayStemClash) {
      if (stemRel.type === "상생") {
        matches.push({ kind: "일간상생", icon: "🌱", tone: "good",
          title: "일간 " + aDay.stemHanja + " · " + bDay.stemHanja + " — 상생",
          desc: "한쪽의 기운이 다른 쪽을 자연스럽게 키워 주는 관계예요." });
      } else if (stemRel.type === "상극") {
        matches.push({ kind: "일간상극", icon: "🔥", tone: "warn",
          title: "일간 " + aDay.stemHanja + " · " + bDay.stemHanja + " — 상극",
          desc: "서로 다른 기운이 부딪히는 관계라 서로의 다름을 이해하는 노력이 케미를 살려요." });
      } else {
        matches.push({ kind: "일간같음", icon: "🤝", tone: "good",
          title: "일간 " + aDay.stemHanja + " · " + bDay.stemHanja + " — 같은 오행",
          desc: "같은 기운이라 말이 잘 통하고 편안한 동질감이 있어요." });
      }
    }
    if (dayYukhap) {
      matches.push({ kind: "육합", icon: "🧲", tone: "good",
        title: "일지 " + aDay.branchHanja + "·" + bDay.branchHanja + " 육합",
        desc: "배우자 자리(일지)가 육합으로 묶여 가까워지고 오래가는 힘이 강해요." });
    }
    if (dayClash) {
      matches.push({ kind: "육충", icon: "💥", tone: "warn",
        title: "일지 " + aDay.branchHanja + "·" + bDay.branchHanja + " 육충",
        desc: "배우자 자리가 충을 이뤄 생활 리듬·주장이 부딪히기 쉬워요. 일정과 역할을 미리 정하면 훨씬 편해져요." });
    }
    if (daySamhap) {
      matches.push({ kind: "반합", icon: "🔗", tone: "good",
        title: "일지 " + aDay.branchHanja + "·" + bDay.branchHanja + " 반합 (" + daySamhapHanja + ")",
        desc: "일지가 삼합의 반합을 이뤄 같은 방향을 바라보는 힘이 있어요." });
    }
    if (dayHyung) {
      matches.push({ kind: "형", icon: "🌀", tone: "warn",
        title: "일지 " + aDay.branchHanja + "·" + bDay.branchHanja + " 형",
        desc: "서로 신경을 많이 쓰는 사이예요. 예민한 부분을 건드리지 않도록 배려가 필요해요." });
    }
    if (dayPa && !dayYukhap) {
      matches.push({ kind: "파", icon: "🧩", tone: "warn",
        title: "일지 " + aDay.branchHanja + "·" + bDay.branchHanja + " 파",
        desc: "사소한 부분에서 틀어지기 쉬워요. 흐지부지 넘기기보다 바로 짚고 넘어가면 괜찮아요." });
    }
    if (dayHae) {
      matches.push({ kind: "해", icon: "🌫️", tone: "warn",
        title: "일지 " + aDay.branchHanja + "·" + bDay.branchHanja + " 해",
        desc: "말이 엇갈리거나 오해가 쌓이기 쉬운 자리예요." });
    }
    if (dayWonjin) {
      matches.push({ kind: "원진", icon: "💭", tone: "warn",
        title: "일지 " + aDay.branchHanja + "·" + bDay.branchHanja + " 원진",
        desc: "알고 지내면 지낼수록 미운 정이 드는 관계 — 감정 표현을 부드럽게 하면 관계로 남아요." });
    }
    // 그 외 기둥 사이의 합·충 (일주 제외)
    var otherCombines = allStemCombine - (dayCombine ? 1 : 0);
    var otherYukhap = allYukhap - (dayYukhap ? 1 : 0);
    var otherClash = allClash - (dayClash ? 1 : 0);
    var otherStemClash = allStemClash - (dayStemClash ? 1 : 0);
    var otherHyung = allHyung - (dayHyung ? 1 : 0);
    if (otherCombines > 0) {
      matches.push({ kind: "천간합", icon: "✨", tone: "good", title: "천간합 " + otherCombines + "곳",
        desc: "일주 외에도 천간에 합이 있어 주변 기둥에서 은근히 같은 방향을 바라봐요." });
    }
    if (otherYukhap > 0) {
      matches.push({ kind: "육합", icon: "🫶", tone: "good", title: "지지 육합 " + otherYukhap + "곳",
        desc: "일지 외에도 육합이 있어 생활 곳곳에서 서로 맞물리는 부분이 많아요." });
    }
    if (otherClash > 0) {
      matches.push({ kind: "충", icon: "⚡", tone: "warn", title: "지지 충 " + otherClash + "곳",
        desc: "충이 겹치면 생활 감각·가치관이 자주 부딪혀요. 규칙과 여유를 정해 두면 도움이 돼요." });
    }
    if (otherStemClash > 0) {
      matches.push({ kind: "천간충", icon: "🌩️", tone: "warn", title: "천간 충 " + otherStemClash + "곳",
        desc: "고집이 맞부딪힐 수 있어요. 결정은 번갈아 양보하는 규칙이 좋아요." });
    }
    if (otherHyung > 0) {
      matches.push({ kind: "형", icon: "🌀", tone: "warn", title: "지지 형 " + otherHyung + "곳",
        desc: "서로 은근히 신경 쓰는 부분이 늘어나는 구조예요. 예민한 주제는 한 박자 쉬어가세요." });
    }

    // 오행 보완도
    var compNotes = [];
    var compScore = 0;
    EL_CYCLE.forEach(function (el) {
      var sa = a.elements.share[el], sb = b.elements.share[el];
      if (sa < 0.08 && sb >= 0.16) { compScore += Math.min(8, Math.round((sb - sa) * 25)); compNotes.push({ el: el, from: "b", to: "a" }); }
      else if (sb < 0.08 && sa >= 0.16) { compScore += Math.min(8, Math.round((sa - sb) * 25)); compNotes.push({ el: el, from: "a", to: "b" }); }
    });
    compScore = Math.min(20, compScore);
    // 8글자 기준 오행 카드
    var elCompare = EL_CYCLE.map(function (el) {
      return { el: el, hanja: EL_HANJA[el], a: a.elements.count[el], b: b.elements.count[el], aPct: a.elements.pct[el], bPct: b.elements.pct[el] };
    });

    // ── 5축 점수 ──
    var s = { attr: 62, talk: 62, money: 62, trust: 64, last: 60 };
    if (dayCombine) { s.attr += 15; s.talk += 10; s.trust += 8; s.last += 6; }
    else if (stemRel.type === "상생") { s.attr += 9; s.talk += 9; s.trust += 8; s.money += 4; s.last += 4; }
    else if (stemRel.type === "같음") { s.attr += 4; s.talk += 6; s.trust += 4; s.last += 2; }
    else { s.attr -= 6; s.talk -= 5; s.trust -= 4; }
    if (dayStemClash) { s.talk -= 6; s.trust -= 5; s.attr -= 3; }
    if (dayYukhap) { s.attr += 11; s.talk += 6; s.trust += 9; s.last += 14; s.money += 4; }
    if (dayClash) { s.attr -= 5; s.talk -= 6; s.trust -= 6; s.last -= 8; }
    if (dayHyung) { s.trust -= 5; s.last -= 4; }
    if (dayPa) { s.talk -= 3; s.last -= 3; }
    if (dayHae) { s.talk -= 3; s.last -= 3; }
    if (dayWonjin) { s.talk -= 5; s.trust -= 5; s.last -= 3; }
    if (daySamhap === "반합") { s.trust += 5; s.last += 7; s.attr += 4; s.talk += 3; }

    // 전체 기둥 합·충 집계
    s.attr += Math.min(otherCombines, 2) * 3;
    s.talk += Math.min(otherYukhap, 2) * 3;
    s.talk -= Math.min(otherStemClash, 2) * 2;
    s.talk -= Math.min(otherClash, 3) * 2;
    s.trust -= Math.min(otherHyung, 2) * 2;
    s.last -= Math.min(otherClash, 3) * 2;
    s.last -= Math.min(otherHyung, 2) * 2;
    s.trust -= Math.min(allPa + allHae, 3) * 1;
    s.talk -= Math.min(allWonjin, 2) * 2;

    // 오행 보완
    var compCentered = compScore - 7; // -7..13
    s.money += Math.round(compCentered * 1.0);
    s.last += Math.round(compCentered * 0.6);
    s.trust += Math.round(compCentered * 0.4);
    // 오행이 서로 같은 쪽에 쏠리면 약한 감점
    if (compScore === 0) { s.money -= 2; }

    // 십신·구조
    var aG = a.elements.groups, bG = b.elements.groups;
    var aRe = aG["재성"] >= 1.5, bRe = bG["재성"] >= 1.5;
    if (aRe && bRe) s.money += 5; else if (!aRe && !bRe) s.money -= 4; else s.money += 1;
    var aSik = aG["식상"] >= 1.0, bSik = bG["식상"] >= 1.0;
    if (aSik && bSik) s.talk += 5; else if (aSik || bSik) s.talk += 2;
    var aIn = aG["인성"] >= 1.2, bIn = bG["인성"] >= 1.2;
    if (aIn && bIn) s.trust += 4; else if (aIn || bIn) s.trust += 2;
    var aGwan = aG["관성"] >= 1.2, bGwan = bG["관성"] >= 1.2;
    if (aGwan && bGwan) s.trust += 4; else if (aGwan || bGwan) s.trust += 2;
    var aBi = aG["비겁"] >= 2.0, bBi = bG["비겁"] >= 2.0;
    if (aBi && bBi) s.attr -= 3;

    // 매력살
    var charmA = a.sinsal.some(function (x) { return x.key === "도화살" || x.key === "홍염살"; });
    var charmB = b.sinsal.some(function (x) { return x.key === "도화살" || x.key === "홍염살"; });
    if (charmA && charmB) s.attr += 6; else if (charmA || charmB) s.attr += 3;

    // 음양
    if ((aDay.stem % 2) !== (bDay.stem % 2)) { s.attr += 3; s.last += 3; }

    // 핵심 케미(천간합·육합·반합)가 겹치면 시너지 보너스
    var goodCount = 0;
    ["천간합", "육합", "반합", "일간상생"].forEach(function (k) { if (matches.some(function (m) { return m.tone === "good" && m.kind === k; })) goodCount++; });
    if ((dayCombine || dayYukhap || daySamhap) && goodCount >= 2) { Object.keys(s).forEach(function (k) { s[k] += 4; }); }
    if (goodCount >= 3) { Object.keys(s).forEach(function (k) { s[k] += 3; }); }

    COMPAT_AXES.forEach(function (ax) { s[ax.key] = Math.max(22, Math.min(99, Math.round(s[ax.key]))); });
    var total = 0;
    COMPAT_AXES.forEach(function (ax) { total += s[ax.key] * rel.weights[ax.key]; });
    total = Math.max(30, Math.min(98, Math.round(total)));

    var tier = total >= 82 ? "hot" : (total >= 68 ? "good" : (total >= 54 ? "mild" : "work"));
    // 일주(일간·일지)에서 바로 일어난 매칭을 우선, 그다음 종류별 우선순위
    var bestMatch = null, worstMatch = null;
    var goodOnes = matches.filter(function (m) { return m.tone === "good"; });
    var warnOnes = matches.filter(function (m) { return m.tone === "warn"; });
    function pickMatch(list, prio) {
      return list.slice().sort(function (x, y) {
        var dx = x.title.indexOf("곳") === -1 ? 0 : 1;
        var dy = y.title.indexOf("곳") === -1 ? 0 : 1;
        if (dx !== dy) return dx - dy;
        return mod(prio.indexOf(x.kind) + 20, 20) - mod(prio.indexOf(y.kind) + 20, 20);
      })[0];
    }
    if (goodOnes.length) bestMatch = pickMatch(goodOnes, ["천간합", "육합", "반합", "일간상생", "일간같음"]);
    if (warnOnes.length) worstMatch = pickMatch(warnOnes, ["육충", "천간충", "원진", "형", "충", "해", "파", "일간상극"]);

    var result = {
      relKey: rel.key, relName: rel.name, relEmoji: rel.emoji,
      total: total, tier: tier, badge: rel.badge[tier],
      axes: COMPAT_AXES.map(function (ax) { return { key: ax.key, name: ax.name, score: s[ax.key] }; }),
      scores: s,
      matches: matches,
      elCompare: elCompare,
      compNotes: compNotes, compScore: compScore,
      dayStemCombine: dayCombine, dayStemClash: dayStemClash, dayStemRelation: stemRel.type,
      dayYukhap: dayYukhap, dayClash: dayClash, dayHyung: dayHyung, dayPa: dayPa, dayHae: dayHae, dayWonjin: dayWonjin,
      daySamhap: daySamhap, daySamhapHanja: daySamhapHanja,
      allStemCombine: allStemCombine, allStemClash: allStemClash, allYukhap: allYukhap, allClash: allClash,
      allHyung: allHyung, allPa: allPa, allHae: allHae, allWonjin: allWonjin,
      charmA: charmA, charmB: charmB
    };
    result.review = buildCompatReview(a, b, rel, result);
    return result;
  }

  /* ══════════════ 11. 메인: 사주 계산 ══════════════ */
  function computeChart(inp) {
    inp = inp || {};
    var calendar = inp.calendar === "lunar" ? "lunar" : "solar";
    var inputYear = Number(inp.year), inputMonth = Number(inp.month), inputDay = Number(inp.day);
    if (inputYear < YEAR_MIN || inputYear > YEAR_MAX) throw new Error("연도는 " + YEAR_MIN + "~" + YEAR_MAX + "년 사이에서 선택해 주세요.");
    var solar;
    if (calendar === "lunar") {
      solar = lunarToSolar(inputYear, inputMonth, inputDay, !!inp.leap);
      if (!solar) throw new Error("음력 날짜를 확인해 주세요. 선택한 달에는 그 날짜가 없습니다.");
    } else {
      if (inputMonth < 1 || inputMonth > 12 || inputDay < 1 || inputDay > daysInSolarMonth(inputYear, inputMonth)) {
        throw new Error("양력 날짜를 확인해 주세요.");
      }
      solar = { y: inputYear, m: inputMonth, d: inputDay };
    }
    var unknownTime = !!inp.unknownTime || inp.hour === null || inp.hour === undefined;
    var hour = unknownTime ? 12 : Number(inp.hour);
    var minute = unknownTime ? 0 : Number(inp.minute || 0);
    var offsetMin = (typeof inp.offsetMin === "number") ? inp.offsetMin : regionOffset(inp.region || "seoul", inp.longitude);
    var gender = inp.gender === "F" ? "F" : "M";
    var yaja = !!inp.yaja;

    var birthAbs = dayNum(solar.y, solar.m, solar.d) * 1440 + hour * 60 + minute; // KST 벽시계
    var solarAbs = birthAbs + offsetMin; // 진태양시 보정 후
    var sd = dtFromAbsMin(solarAbs);
    var sdn = Math.floor(solarAbs / 1440);

    // 연주·월주 (절입 시각은 KST 기준 그대로 비교)
    var y0 = solar.y;
    var ipchunAbs = termAbsMin(y0, 1);
    var sajuYear = birthAbs >= ipchunAbs ? y0 : y0 - 1;
    var yearIdx = mod(sajuYear - 1984, 60);
    var yStem = yearIdx % 10, yBranch = yearIdx % 12;

    var sohanAbs = termAbsMin(y0, 0);
    var mBranch, jieIdx, termYear, mTermAbs;
    if (birthAbs < sohanAbs) {
      mBranch = 0; jieIdx = 11; termYear = y0 - 1; mTermAbs = termAbsMin(y0 - 1, 11);
    } else {
      jieIdx = 0;
      for (var i = 1; i < 12; i++) {
        if (birthAbs >= termAbsMin(y0, i)) jieIdx = i; else break;
      }
      mBranch = JIE_BRANCH[jieIdx]; termYear = y0; mTermAbs = termAbsMin(y0, jieIdx);
    }
    var tigerStem = (mod(yStem, 5) * 2 + 2) % 10;
    var mStem = mod(tigerStem + mod(mBranch - 2, 12), 10);

    // 일주 (진태양시 보정 후 날짜 기준, 23시는 조자시=그날 / 야자시=다음날)
    var dayDN = sdn;
    var yajaShifted = false;
    if (!unknownTime && yaja && sd.h === 23) { dayDN = sdn + 1; yajaShifted = true; }
    var dayIdx = mod(dayDN + 17, 60);
    var dStem = dayIdx % 10, dBranch = dayIdx % 12;

    // 시주
    var hPillar = null;
    if (!unknownTime) {
      var hBranch = Math.floor(mod(sd.h * 60 + sd.min + 60, 1440) / 120);
      var ziStem = (dStem % 5) * 2 % 10;
      var hStem = (ziStem + hBranch) % 10;
      hPillar = { stem: hStem, branch: hBranch };
    }

    var pil = [
      { key: "year", stem: yStem, branch: yBranch },
      { key: "month", stem: mStem, branch: mBranch },
      { key: "day", stem: dStem, branch: dBranch }
    ];
    if (hPillar) pil.push({ key: "hour", stem: hPillar.stem, branch: hPillar.branch });

    var rich = enrichPillars(pil, dStem, dayIdx);
    var pillars = rich.pillars;
    var el = computeElementData(pil, dStem);
    var strength = strengthFromGroups(el.groups);
    var gyeok = computeGyeokguk(pil, dStem);
    var yongsin = computeYongsin(el, strength, pil, dStem);
    var monthIdx60 = sexIdx(mStem, mBranch);
    var daeun = computeDaeun(birthAbs, solar.y, monthIdx60, yStem, gender, dStem);
    var seun = computeSeun2027(pil, dStem);
    var monthly = computeMonthly2027(pil, dStem);
    var lunar = solarToLunar(solar.y, solar.m, solar.d);

    var chart = {
      ok: true,
      calendar: calendar,
      solar: solar,
      lunar: lunar || { y: inputYear, m: inputMonth, d: inputDay, leap: !!inp.leap },
      lunarInput: calendar === "lunar" ? { y: inputYear, m: inputMonth, d: inputDay, leap: !!inp.leap } : null,
      gender: gender,
      unknownTime: unknownTime,
      yaja: yaja, yajaShifted: yajaShifted,
      inputHour: hour, inputMinute: minute,
      offsetMin: offsetMin,
      regionName: inp.region ? regionName(inp.region) : (inp.offsetMin !== undefined ? "직접 보정" : "서울"),
      corrected: sd,
      birthAbs: birthAbs,
      sajuYear: sajuYear,
      yearIdx: yearIdx,
      monthIdx60: monthIdx60,
      monthTerm: {
        name: JIE_NAME[jieIdx], hanja: JIE_HANJA[jieIdx],
        abs: mTermAbs, text: fmtDateAbsMin(mTermAbs), year: termYear
      },
      pillars: pillars,
      dayStem: dStem, dayBranch: dBranch,
      dayStemHanja: STEMS[dStem], dayStemKr: STEMS_KR[dStem], dayElement: STEM_EL[dStem],
      dayStemYang: isYangStem(dStem),
      dayElementHanja: EL_HANJA[STEM_EL[dStem]],
      elements: el,
      strength: strength,
      gyeokguk: gyeok,
      yongsin: yongsin,
      sinsal: rich.sinsal,
      gongmang: rich.gongmang,
      gongmangBranches: rich.gongmangBranches,
      daeun: daeun,
      seun2027: seun,
      monthly2027: monthly
    };
    chart.texts = buildSajuTexts(chart);
    chart.summary = buildSajuSummary(chart);
    return chart;
  }

  /* ===== 파트 2 (문구·궁합 풀이·요약) 은 이어 붙여진다 ===== */
    /* ══════════════ 12. 문구 테이블 ══════════════ */
  var DAY_PERSONALITY = [
    "곧게 뻗는 큰 나무처럼 원칙과 방향이 분명한 사람이에요. 시작하는 힘과 리더십이 있고, 한번 정한 길은 묵묵히 밀고 나가요. 다만 고집이 세 보일 수 있으니 주변 의견을 한 번 더 듣는 여유가 약이 됩니다.",
    "담쟁이덩굴처럼 유연하게 환경을 타고 자라는 사람이에요. 섬세하고 적응력이 좋아 사람들 사이에서 부드럽게 어울리며, 필요할 때는 끈기 있게 끝까지 해내요. 혼자 다 짊어지기보다 기댈 곳을 만들어 두면 훨씬 편안해집니다.",
    "한낮의 태양처럼 밝고 열정적인 사람이에요. 표현이 솔직하고 앞장서서 분위기를 끌어올리며, 사람들을 편안하게 만드는 힘이 있어요. 기세가 오를 때일수록 체력과 일정에 여유를 두는 게 좋습니다.",
    "촛불처럼 은은하게 주변을 따뜻하게 밝히는 사람이에요. 감정이 섬세하고 직관이 밝으며, 마음에 든 일에는 집요할 만큼 깊이 파고들어요. 혼자 삭이는 일이 없도록 생각을 자주 꺼내 놓는 습관이 도움이 됩니다.",
    "산처럼 묵직하고 넉넉한 사람이에요. 믿음직스럽고 중심이 잡혀 있어 주변에서 기대를 많이 받으며, 급하지 않게 차근차근 밀고 나가는 힘이 있어요. 다만 변화가 필요할 때는 한발 먼저 움직이는 연습이 필요합니다.",
    "기름진 논밭처럼 모든 것을 품어 키우는 사람이에요. 현실 감각이 좋고 세심하며, 사람과 일을 조용히 챙겨 뒤에서 큰 역할을 해요. 신경 쓸 일이 많아지면 속이 답답해지기 쉬우니 내 일과 남의 일을 구분해 두세요.",
    "단단한 쇠처럼 결단력과 추진력이 있는 사람이에요. 옳고 그름이 분명하고 불필요한 것을 덜어내는 데 능하며, 위기 상황에서 중심을 잡아요. 말이 칼처럼 날카로워지지 않도록 부드러운 표현을 의식하면 좋습니다.",
    "보석처럼 섬세하고 깨끗한 감각의 소유자예요. 완성도를 중요하게 여기고 미적 감각과 자존감이 높으며, 작은 것도 정교하게 다듬어요. 스스로에게 엄격해지기 쉬우니 '충분히 잘하고 있다'고 인정해 주세요.",
    "큰 바다처럼 넓고 스케일이 큰 사람이에요. 생각이 유연하고 포용력이 있어 사람을 가리지 않으며, 흐름을 읽어 기회를 잡는 감각이 좋아요. 다만 계획만 커지지 않도록 작은 마감부터 챙기면 실력이 더 단단해집니다.",
    "이슬비처럼 조용히 스며들어 사람의 마음을 읽는 사람이에요. 관찰력과 감수성이 뛰어나고, 눈에 띄지 않게 상황을 챙기는 지혜가 있어요. 생각이 많아질 때는 몸을 움직이거나 글로 적어 내려놓는 게 도움이 됩니다."
  ];
  var STRENGTH_TEXT = {
    "신강": "기운이 넘쳐 스스로 밀고 나가는 힘이 큰 사주예요. 내 뜻대로 끌고 가기 좋지만, 때로는 주변을 살피고 기운을 나누는 것이 더 큰 결실을 만듭니다.",
    "중화": "치우치지 않고 균형이 잡힌 사주예요. 상황에 따라 유연하게 움직이며, 큰 기복 없이 꾸준히 힘을 쌓아가는 편입니다.",
    "신약": "섬세하고 주변의 영향을 잘 받는 사주예요. 혼자 무리하기보다 든든한 사람과 환경을 곁에 두면 힘이 배로 실력이 됩니다."
  };
  var GROUP_TRAIT = {
    "비겁": "자아와 추진력이 강해 내 주관이 뚜렷하고, 친구·동료와 함께할 때 힘이 나는 편이에요.",
    "식상": "표현과 재능이 살아 있어 아이디어가 많고, 말·글·창작·활동에서 빛을 발해요.",
    "재성": "현실 감각과 목표 의식이 좋아 기회를 잡고 수익으로 연결하는 데 능해요.",
    "관성": "책임감과 규율이 바르고, 맡은 자리에서 신뢰를 얻어 명예·직책과 인연이 깊어요.",
    "인성": "배움과 안정을 중시하고, 윗사람·스승의 도움을 잘 받아 생각의 깊이가 있어요."
  };
  var GYEOK_DESC = {
    "건록격": "스스로 일어서는 자수성가형 — 맡은 일을 주도적으로 해내는 사주예요.",
    "양인격": "추진력과 승부욕이 강한 사주 — 큰일을 밀고 나가는 힘이 있지만 속도 조절이 필요해요.",
    "식신격": "먹고 사는 복과 표현력이 좋은 사주 — 꾸준히 만들어 내는 일에 강해요.",
    "상관격": "재치와 표현력이 뛰어난 사주 — 틀에 박히기보다 나만의 방식으로 두각을 나타내요.",
    "편재격": "활동 반경이 넓고 기회를 잡는 감각이 좋은 사주 — 사업·영업·투자 감각이 살아 있어요.",
    "정재격": "성실하고 현실적인 사주 — 꾸준히 모으고 지키는 재물 관리에 강해요.",
    "편관격": "결단력과 카리스마가 있는 사주 — 어려운 자리에서 힘을 발휘해요.",
    "정관격": "예의 바르고 책임감이 강한 사주 — 조직에서 신뢰를 쌓으며 성장해요.",
    "편인격": "남다른 시각과 전문성이 있는 사주 — 한 분야를 깊이 파고들 때 빛나요.",
    "정인격": "배움과 자격에 인연이 깊은 사주 — 안정과 명예를 함께 챙기기 좋아요."
  };
  var TEN_GOD_YEAR = {
    "비견": "스스로의 판을 넓히기 좋은 해예요. 독립·새 출발·내 이름으로 하는 일에 힘이 실리지만, 경쟁과 지출도 함께 늘 수 있어요.",
    "겁재": "경쟁과 변화의 기운이 큰 해예요. 과감하게 도전하되 동업·보증·큰 지출은 한 번 더 확인하는 신중함이 필요해요.",
    "식신": "표현과 활동, 복이 따르는 해예요. 새로 배우거나 만들어 내는 일, 건강한 취미와 콘텐츠 활동에 좋은 흐름이에요.",
    "상관": "재능과 재치가 빛나는 해예요. 창작·영업·홍보에서 성과가 나기 쉽지만, 말과 자존심 다툼은 조심하세요.",
    "편재": "기회와 활동의 폭이 넓어지는 해예요. 부업·사업·영업 등 움직이며 찾는 수익에 유리하되, 과한 지출은 경계하세요.",
    "정재": "꾸준한 수입과 성실함이 결실을 맺는 해예요. 안정적인 재물 관리와 계획에 좋아요.",
    "편관": "책임과 도전이 커지는 해예요. 어려운 일을 맡거나 승부를 걸어야 할 일이 있지만, 잘 넘기면 한 단계 성장합니다.",
    "정관": "명예·책임·공식 자리의 기운이 드는 해예요. 시험·승진·계약·자격 등 공적인 일에 좋아요.",
    "편인": "생각과 공부가 깊어지는 해예요. 자격증·연구·새 분야 탐색에 좋고, 고민이 많아지면 루틴을 지키세요.",
    "정인": "배움과 지원, 안정의 기운이 드는 해예요. 공부·계약·문서·윗사람의 도움에 좋아요."
  };
  var TEN_GOD_SHORT = {
    "비견": "내 페이스로 밀고 나가는 해 — 경쟁·지출은 한 박자 쉬어가기",
    "겁재": "경쟁과 변화가 큰 해 — 큰 지출·보증은 신중하게",
    "식신": "표현·활동·복이 따르는 해 — 배우고 만들어 내기 좋아요",
    "상관": "재능과 재치가 빛나는 해 — 말다툼만 조심하면 좋아요",
    "편재": "기회와 활동이 넓어지는 해 — 움직이며 수익 찾기 좋아요",
    "정재": "꾸준한 수입과 성실함이 빛나는 해 — 안정적 재물 관리",
    "편관": "책임과 도전이 커지는 해 — 잘 넘기면 한 단계 성장",
    "정관": "명예·책임·공식 자리의 해 — 시험·승진·계약에 좋아요",
    "편인": "생각과 공부가 깊어지는 해 — 자격·연구·새 분야 탐색",
    "정인": "배움과 지원, 안정의 해 — 문서·윗사람의 도움에 좋아요"
  };
  var MONTH_SHORT = {
    "비견": "자신감이 오르는 달 — 내 페이스대로 밀어붙이기 좋아요.",
    "겁재": "경쟁·지출이 겹치기 쉬운 달 — 큰 결정은 한 박자 쉬어가세요.",
    "식신": "활력과 창의가 살아나는 달 — 맛있는 것, 만들기, 새 시도에 좋아요.",
    "상관": "표현이 풍성한 달 — 홍보·발표엔 좋고, 말다툼은 조심하세요.",
    "편재": "움직이며 기회를 찾는 달 — 영업·부업·활동에 활기가 돕니다.",
    "정재": "차곡차곡 모으기 좋은 달 — 수입·저축·계획 정리에 유리해요.",
    "편관": "일이 몰리고 긴장이 오르는 달 — 우선순위를 정하면 버틸 만해요.",
    "정관": "공적인 일이 잘 풀리는 달 — 시험·보고·계약에 좋은 흐름이에요.",
    "편인": "생각이 깊어지는 달 — 공부·기획에 좋지만 잡생각은 덜어내세요.",
    "정인": "도움과 안정이 따르는 달 — 배움·문서·휴식에 좋아요."
  };
  var MONTH_TONE = { "비견": "calm", "겁재": "caution", "식신": "good", "상관": "caution", "편재": "good", "정재": "good", "편관": "caution", "정관": "good", "편인": "calm", "정인": "good" };
  var EL_CAREER = {
    "목": "교육, 콘텐츠·출판, 기획, 유통, 섬유, 원예처럼 '키우고 뻗어 나가는' 일",
    "화": "마케팅·홍보, 방송·엔터, 요식·카페, 뷰티, 전자·IT 서비스처럼 사람의 열기를 다루는 일",
    "토": "부동산·중개, 유통·물류, 농식품, 상담·중재, 생활용품처럼 안정과 신뢰가 바탕인 일",
    "금": "금융·회계, 법무·계약, 기계·제조, 정밀·품질, 정리·감정처럼 기준과 결단이 필요한 일",
    "수": "무역·운송, 여행·숙박, 온라인 판매, 수리·서비스, 외국어처럼 흐름과 유동성이 큰 일"
  };
  var EL_HEALTH_STRONG = {
    "목": "목(木) 기운이 왕성해 기획·시작이 많은 만큼 눈·어깨·목의 피로가 쌓이기 쉬워요. 틈틈이 스트레칭하고 눈을 자주 쉬게 해 주세요.",
    "화": "화(火) 기운이 강해 열정이 넘치지만 밤늦게까지 흥분이 이어지면 수면 리듬이 흐트러져요. 잠들기 전 화면 밝기를 줄이고 따뜻한 물로 몸을 가라앉히세요.",
    "토": "토(土) 기운이 강해 생각과 책임이 쌓이기 쉬워요. 식사를 규칙적으로 하고 가벼운 산책으로 몸을 풀어 주세요.",
    "금": "금(金) 기운이 강해 결단력이 좋지만 긴장과 건조함이 쌓이기 쉬워요. 실내 습도·수분 보충과 깊은 호흡을 챙기세요.",
    "수": "수(水) 기운이 강해 생각이 많아지고 감정이 가라앉기 쉬워요. 물가 산책·충분한 수면·따뜻한 음료로 균형을 잡으세요."
  };
  var EL_HEALTH_WEAK = {
    "목": "목 기운이 약한 편이니 신선한 녹색 채소와 이른 아침 산책, 규칙적인 기상으로 기운을 살려 주세요.",
    "화": "화 기운이 약한 편이니 햇빛을 받고 몸을 따뜻하게 하는 생활이 기운을 살립니다.",
    "토": "토 기운이 약한 편이니 끼니를 거르지 말고 따뜻한 밥으로 속을 든든하게 챙기세요.",
    "금": "금 기운이 약한 편이니 깊게 호흡하고 스크린 앞에 머문 시간을 줄여 주세요.",
    "수": "수 기운이 약한 편이니 물 마시기를 자주 잊지 말고 늦은 밤 활동을 줄여 수면을 챙기세요."
  };
  var BRANCH_LOVE = [
    "배우자 자리에 子가 있어 배우자는 활동적이고 머리가 빠른 사람 — 서로의 공간을 존중할 때 오래갑니다.",
    "배우자 자리에 丑 — 성실하고 내실 있는 사람과 인연이 깊어요.",
    "배우자 자리에 寅 — 진취적이고 추진력 있는 사람과 잘 어울려요.",
    "배우자 자리에 卯 — 다정하고 감각적인 사람, 분위기와 배려가 중요한 인연이에요.",
    "배우자 자리에 辰 — 듬직하고 현실적인 사람과 어울려요.",
    "배우자 자리에 巳 — 열정적이고 표현이 분명한 사람과 인연이 깊어요.",
    "배우자 자리에 午 — 밝고 적극적인 사람, 함께 있으면 에너지가 오르는 인연이에요.",
    "배우자 자리에 未 — 온화하고 포용력 있는 사람과 잘 어울려요.",
    "배우자 자리에 申 — 재치와 행동력이 있는 사람, 유연한 대화가 잘 통하는 인연이에요.",
    "배우자 자리에 酉 — 깔끔하고 섬세한 사람, 취향과 생활 리듬을 맞춰 가면 좋아요.",
    "배우자 자리에 戌 — 책임감이 강하고 믿음직한 사람과 어울려요.",
    "배우자 자리에 亥 — 넓은 마음과 유머가 있는 사람, 편안함을 주는 인연이에요."
  ];

  function topGodGroup(ch) {
    var g = ch.elements.groups;
    var order = ["비겁", "식상", "재성", "관성", "인성"];
    var best = order[0];
    order.forEach(function (k) { if (g[k] > g[best]) best = k; });
    return best;
  }

  /* ══════════════ 13. 정통사주 5대 풀이 문구 ══════════════ */
  function buildSajuTexts(ch) {
    var ds = ch.dayStem, g = ch.elements.groups, seun = ch.seun2027;
    var top = topGodGroup(ch);
    var yong = ch.yongsin.yong, yongH = EL_HANJA[yong];
    var texts = {};

    /* 1) 성격·기질 */
    texts.personality = [
      DAY_PERSONALITY[ds] + " " + STRENGTH_TEXT[ch.strength.label],
      "가장 두드러진 기운은 「" + top + "」으로, " + GROUP_TRAIT[top] + " 월지로 보면 " + GYEOK_DESC[ch.gyeokguk.name],
      "용신 " + yong + "(" + yongH + ")의 기운을 살리는 선택이 잘 맞아요. " + (ch.yongsin.johu || "")
    ].filter(Boolean);

    /* 2) 재물운 */
    var w = [];
    var re = g["재성"], sik = g["식상"];
    if (ch.strength.label === "신강") {
      if (re >= 1.8) w.push("기운이 탄탄하고 재성도 함께 받쳐 주는 사주라, 노력한 만큼 재물이 따라오는 편이에요. 기회가 오면 망설이지 않고 잡는 결단력이 강점이에요.");
      else w.push("기운은 탄탄한데 재성(재물의 그릇)이 아직 얇은 편이에요. 식상(재능·표현)으로 돈이 되는 길을 먼저 뚫어 두면 재물운이 점점 커져요.");
    } else if (ch.strength.label === "신약") {
      if (re >= 1.8) w.push("재물의 기운은 크게 보이지만 체력과 환경이 받쳐 줄 때 실현되는 구조예요. 무리한 투자보다 안정적인 흐름을 챙기고, 혼자보다 함께 일할 때 수익이 커져요.");
      else w.push("재물운은 꾸준함형이에요. 한 번에 크게 벌기보다 작은 목표를 차곡차곡 쌓는 루틴이 재물을 불러요.");
    } else {
      w.push("들어오는 것과 나가는 것의 균형이 잡힌 사주예요. 수입·지출을 함께 기록하면 새는 돈을 막고 재물을 키우기 좋아요.");
    }
    if (g["편재"] > g["정재"] && g["편재"] >= 1.0) w.push("편재가 강해 움직이며 기회를 잡는 활동형 재물에 강해요. 부업·영업·거래처럼 발로 뛰는 일에서 수익이 잘 붙어요.");
    else if (g["정재"] >= 1.0) w.push("정재가 받쳐 줘 안정적으로 모으는 재물에 강해요. 급한 일에 쓸 비상금을 먼저 떼어 두면 마음이 든든해져요.");
    else w.push("재성의 기운이 옅은 편이라 재물은 '한 번에 크게 버는 힘'보다 '모으는 습관'에서 커져요. 통장을 나눠 두는 것만으로도 효과가 있어요.");
    if (sik >= 1.8) w.push("식상이 살아 있어 아이디어·콘텐츠·기술이 수입으로 이어지기 좋은 구조예요.");
    if (seun.stemGod === "식신" || seun.stemGod === "상관") w.push("2027년에는 재능·활동이 재물로 이어지기 좋은 흐름이에요. 새 수입원을 가볍게 실험해 보기 좋아요.");
    else if (seun.stemGod === "편재" || seun.stemGod === "정재") w.push("2027년은 재물의 기운이 직접 들어오는 해예요. 기회가 오는 만큼 지출도 함께 늘 수 있으니 씀씀이 기준을 먼저 정해 두세요.");
    else if (seun.stemGod === "비견" || seun.stemGod === "겁재") w.push("2027년은 지출·경쟁이 늘기 쉬운 해예요. 보증·공동 지출·충동 구매는 한 번 더 확인하세요.");
    else if (seun.stemGod === "편관" || seun.stemGod === "정관") w.push("2027년은 계약·직책처럼 공적인 자리에서 수입이 잡히기 좋은 해예요.");
    else w.push("2027년은 배움·문서에 투자하면 오래 남는 해예요. 자격·공부에 쓰는 돈은 아끼지 않아도 좋아요.");
    texts.wealth = w;

    /* 3) 직업·사업운 */
    var c = [];
    c.push(GYEOK_DESC[ch.gyeokguk.name]);
    if (g["관성"] >= 1.5) c.push("관성이 받쳐 줘 조직·직장·공적인 자리에서 신뢰를 얻는 형이에요. 맡은 일을 책임감 있게 해내며 승진·자격과도 인연이 깊어요.");
    else c.push("관성이 두터운 편은 아니라 틀에 매이기보다 내 방식대로 일할 때 능률이 오르는 형이에요. 프리랜서·사업·개인 콘텐츠처럼 스스로 판을 짜는 일이 잘 맞아요.");
    if (g["식상"] >= 1.5) c.push("표현·기획·콘텐츠처럼 내 생각을 밖으로 꺼내는 일에 재능이 살아 있어요.");
    c.push("용신 " + yong + "(" + yongH + ")의 기운을 살리는 분야 — " + EL_CAREER[yong] + " 쪽이 잘 맞아요.");
    if (seun.stemGod === "정관" || seun.stemGod === "편관") c.push("2027년에는 공식적인 기회·직책·시험에 좋은 바람이 붑니다. 맡아 달라는 일이 오면 한 번 해 볼 만한 해예요.");
    else if (seun.stemGod === "식신" || seun.stemGod === "상관") c.push("2027년에는 내 재능을 밖으로 보여 주기 좋은 해예요. 포트폴리오·작품·제안서를 준비해 보세요.");
    else if (seun.stemGod === "편재" || seun.stemGod === "정재") c.push("2027년에는 사업·영업·부업 쪽에서 기회가 보이니 작은 시도부터 수익성을 확인해 보세요.");
    else c.push("2027년에는 실력을 다지고 자격·공부를 쌓기에 좋은 해예요. 한 분야를 깊게 파고들면 다음 해에 결실이 따라옵니다.");
    texts.career = c;

    /* 4) 연애·결혼운 */
    var l = [];
    l.push(BRANCH_LOVE[ch.dayBranch]);
    var spouseTotal = ch.gender === "F" ? g["관성"] : g["재성"];
    var spouseName = ch.gender === "F" ? "관성(배우자성)" : "재성(배우자성)";
    if (spouseTotal >= 1.8) l.push(spouseName + "이 뚜렷하게 있어 인연의 자리가 비교적 분명한 편이에요.");
    else if (spouseTotal >= 0.8) l.push(spouseName + "이 적당히 있어, 좋은 인연이 오면 놓치지 않는 눈이 있는 편이에요.");
    else l.push(spouseName + "의 기운이 옅어 인연을 직접 만들어 가는 스타일이에요. 모임·소개처럼 만남의 폭을 넓히면 좋아요.");
    if (ch.gender === "F" && g["정관"] >= 1.0) l.push("정관이 함께해 결혼 후 안정과 신뢰를 중시하는 편이에요.");
    if (ch.gender === "M" && g["정재"] >= 1.0) l.push("정재가 함께해 가정을 꾸준히 챙기는 편이에요.");
    var hasCharm = ch.sinsal.some(function (x) { return x.key === "도화살" || x.key === "홍염살"; });
    if (hasCharm) l.push("도화·홍염의 기운이 있어 이성을 끄는 매력이 좋은 편이에요. 인기가 좋은 만큼 선을 분명히 할 때 관계가 깔끔해져요.");
    var dayRel = seun.relations.filter(function (r) { return r.indexOf("일지") === 0; });
    if (dayRel.some(function (r) { return r.indexOf("육합") !== -1; })) l.push("2027 미(未)가 배우자 자리와 육합을 이뤄, 인연이 가까워지거나 관계가 한층 따뜻해지기 좋은 해예요.");
    else if (dayRel.some(function (r) { return r.indexOf("충") !== -1; })) l.push("2027 미가 배우자 자리와 충을 이뤄 관계의 변동·다툼이 생기기 쉬워요. 중요한 이야기는 차분히 꺼내세요.");
    else if (dayRel.some(function (r) { return r.indexOf("형") !== -1 || r.indexOf("원진") !== -1 || r.indexOf("해") !== -1 || r.indexOf("파") !== -1; })) l.push("2027 미가 배우자 자리에 예민한 자극을 주니, 서운함을 쌓아 두지 말고 부드럽게 표현해 주세요.");
    else if (seun.stemGod === "정관" || seun.stemGod === "정재" || seun.stemGod === "편관" || seun.stemGod === "편재") l.push("2027년은 배우자·인연의 기운이 들어오는 해라 만남·고백·결혼 이야기에 좋은 바람이 붑니다.");
    else l.push("2027년은 관계를 급하게 밀기보다 서로 알아 가는 시간이 어울려요. 좋은 인연은 꾸준한 관심에서 시작됩니다.");
    texts.love = l;

    /* 5) 건강·컨디션 (비의학 생활 조언) */
    var h = [];
    h.push(EL_HEALTH_STRONG[ch.elements.strongest]);
    h.push(EL_HEALTH_WEAK[ch.elements.weakest]);
    if (seun.stemGod === "편관" || seun.stemGod === "정관") h.push("2027년은 책임과 긴장이 커지기 쉬운 해예요. 잠들기 전 10분 숨을 길게 내쉬며 하루를 정리해 보세요.");
    else if (seun.stemGod === "비견" || seun.stemGod === "겁재") h.push("2027년은 약속과 모임이 늘며 체력 소모가 커지기 쉬워요. 빈 날을 미리 비워 두는 게 좋은 컨디션 비법이에요.");
    else if (seun.stemGod === "식신" || seun.stemGod === "상관") h.push("2027년은 활동량이 늘기 좋은 해예요. 즐기면서도 수면 시간만은 지켜 주세요.");
    else h.push("2027년은 마음이 바빠지기 쉬운 해예요. 규칙적인 식사와 산책 같은 작은 루틴이 컨디션을 지켜 줍니다.");
    texts.health = h;

    return texts;
  }

  function buildSajuSummary(ch) {
    var pilTxt = ch.pillars.map(function (p) { return p.ganji; }).join(" ");
    var pilKr = ch.pillars.map(function (p) { return p.ganjiKr; }).join("·");
    var lines = [];
    lines.push("🌙 정통사주 만세력 결과");
    lines.push("사주: " + pilTxt + " (" + pilKr + (ch.unknownTime ? " · 시간 모름" : "") + ")");
    lines.push("일간: " + ch.dayStemHanja + "(" + ch.dayStemKr + ") · " + ch.dayElementHanja + " — " + ch.strength.label + " " + ch.strength.index + "점");
    lines.push("오행(8글자): " + EL_CYCLE.map(function (e) { return e + " " + ch.elements.count[e]; }).join(" / "));
    lines.push("격국: " + ch.gyeokguk.name + " · 용신 " + ch.yongsin.yong + "(" + EL_HANJA[ch.yongsin.yong] + ") · 희신 " + ch.yongsin.hee);
    lines.push("2027 정미년: " + ch.seun2027.stemGod + " 운 — " + TEN_GOD_SHORT[ch.seun2027.stemGod]);
    var cur = ch.daeun.currentIndex >= 0 ? ch.daeun.list[ch.daeun.currentIndex] : null;
    if (cur) lines.push("현재 대운: " + cur.ganji + "(" + cur.ganjiKr + ") · " + cur.startAge + "~" + cur.endAge + "세");
    lines.push("▶ 내 사주 보기: https://pepboy1.github.io/smart-tools/jeongtong-saju/");
    return lines.join("\n");
  }

  /* ══════════════ 14. 궁합 풀이 문구 ══════════════ */
  function buildCompatReview(a, b, rel, res) {
    var an = a.name || "나", bn = b.name || "상대방";
    var aDay = a.pillars[2], bDay = b.pillars[2];
    var good = res.matches.filter(function (m) { return m.tone === "good"; });
    var warn = res.matches.filter(function (m) { return m.tone === "warn"; });
    var prioGood = ["천간합", "육합", "반합", "일간상생", "일간같음"];
    var prioWarn = ["육충", "천간충", "원진", "형", "충", "해", "파", "일간상극"];
    function dayFirst(x, y, prio) {
      var dx = x.title.indexOf("곳") === -1 ? 0 : 1;
      var dy = y.title.indexOf("곳") === -1 ? 0 : 1;
      if (dx !== dy) return dx - dy;
      return mod(prio.indexOf(x.kind) + 20, 20) - mod(prio.indexOf(y.kind) + 20, 20);
    }
    good.sort(function (x, y) { return dayFirst(x, y, prioGood); });
    warn.sort(function (x, y) { return dayFirst(x, y, prioWarn); });
    var bm = good[0] || null, wm = warn[0] || null;

    var dayLine;
    if (res.dayStemCombine) dayLine = "두 사람의 일간이 " + aDay.stemHanja + "·" + bDay.stemHanja + " 천간합으로 묶여, 처음부터 서로에게 끌리는 힘이 강해요.";
    else if (res.dayStemClash) dayLine = "일간이 " + aDay.stemHanja + "·" + bDay.stemHanja + " 천간충이라 정반대 매력에 끌리면서도 생각 차이가 느껴질 수 있어요.";
    else if (res.dayStemRelation === "상생") dayLine = "일간이 " + aDay.stemHanja + "·" + bDay.stemHanja + " 상생 관계라 함께 있으면 기운이 차츰차츰 좋아져요.";
    else if (res.dayStemRelation === "상극") dayLine = "일간이 " + aDay.stemHanja + "·" + bDay.stemHanja + " 상극 관계라 서로 다른 세계에 끌리는 만큼 배려가 포인트예요.";
    else dayLine = "일간이 같은 오행이라 말이 잘 통하고 함께 있으면 편안해요.";

    var compLine = "";
    if (res.compNotes.length) {
      var n0 = res.compNotes[0];
      var provider = n0.from === "b" ? bn : an, receiver = n0.from === "b" ? an : bn;
      compLine = receiver + "에게 부족한 " + n0.el + "(" + EL_HANJA[n0.el] + ") 기운을 " + josa(provider, "이", "가") + " 넉넉히 채워 줘요.";
    } else {
      compLine = "두 사람의 오행이 비슷하게 균형 잡혀 있어 서로 무리 없이 어울려요.";
    }

    var strength = [], conflict = [], tips = [];
    var warnCount = warn.length;

    if (rel.key === "love") {
      strength.push("둘이 함께 있을 때 공기가 달라지는 조합이에요. " + dayLine + " " + compLine);
      if (bm) strength.push("특히 「" + bm.title + "」 — " + bm.desc);
      if (warnCount) conflict.push("살짝 부딪힐 수 있는 지점은 「" + wm.title + "」이에요. " + wm.desc);
      else conflict.push("두 사람 사이에 큰 충·형은 없어 크게 부딪힐 일은 적어요. 다만 서로 표현하는 방식이 달라 서운함이 생길 수 있어요.");
      if (!res.dayStemCombine && res.dayStemRelation === "상극") conflict.push("기본 기운이 서로 당기는 상극이라, 서운함을 쌓아 두기보다 그때그때 말로 풀어 주는 게 좋아요.");
      if (warnCount >= 3) conflict.push("충·형이 여러 곳이라 생각이 많이 다를 수 있어요. 다름을 고치려 하기보다 맞춰 가는 규칙을 정해 보세요.");
      tips.push("서로에게 편한 만큼 당연하게 여기지 않기 — 고맙다는 말 한마디가 케미를 오래 유지해요.");
      if (wm) tips.push("「" + wm.kind + "」 기운이 있을 때는 화제를 돌리거나 장소를 바꾸는 것만으로도 금방 풀려요.");
      if (res.dayStemCombine) tips.push("천간합이 있어 마음만 먹으면 금방 가까워지는 사이예요. 작은 약속을 지키는 것이 신뢰를 가장 빨리 키워요.");
      else tips.push(josa(an, "은", "는") + " 마음에 있는 말을 아끼는 편이니, " + josa(bn, "이", "가") + " 먼저 가볍게 물어봐 주세요. 작은 약속일수록 지키는 모습이 신뢰를 키워요.");
    } else if (rel.key === "crush") {
      strength.push("대화의 온도가 빨리 올라가는 썸 조합이에요. " + dayLine + " " + compLine);
      if (bm) strength.push("무엇보다 「" + bm.title + "」가 있어요. " + bm.desc);
      if (warnCount) conflict.push("조심할 지점은 「" + wm.title + "」 — " + wm.desc);
      else conflict.push("썸 단계에서는 마음이 앞서 연락 템포가 어긋나기 쉬워요. 그 부분만 맞춰도 금방 가까워져요.");
      if (res.scores.attr >= 78) conflict.push("끌림이 강한 만큼 상대의 속도를 배려하는 게 중요해요. 조급함이 설렘을 식히지 않게 천천히 다가가세요.");
      tips.push("답장 속도 기대치가 다를 수 있으니 '편할 때 답장하기'를 자연스럽게 합의해 두면 설렘이 오래가요.");
      if (res.dayStemCombine) tips.push("천간합이 있어 고백·표현에 좋은 인연이에요. 너무 오래 재지 말고 한 번씩 마음을 표현해 보세요.");
      else tips.push("호감 신호를 조금 더 분명하게 표현해 보세요. 이 조합은 솔직함에 잘 반응해요.");
      if (res.compNotes.length) tips.push("데이트 코스나 선물에 " + res.compNotes[0].el + " 계열(따뜻한 색·자연·물가 등)을 곁들이면 기운이 더 잘 맞아요.");
    } else if (rel.key === "married") {
      strength.push("생활 속에서 서로를 챙겨 주는 힘이 보이는 부부 조합이에요. " + dayLine + " " + compLine);
      if (bm) strength.push("특히 「" + bm.title + "」 — " + bm.desc);
      if (warnCount) conflict.push("부딪힐 수 있는 지점은 「" + wm.title + "」이에요. " + wm.desc);
      else conflict.push("큰 충·형은 없지만 생활 리듬과 역할 분담에서 의견이 갈릴 수 있어요.");
      if (res.dayClash) conflict.push("일지 충이 있어 각자에게 필요한 공간과 시간을 서로 존중해 주세요. 따로 쓰는 시간이 오히려 관계를 편안하게 해줘요.");
      if (warnCount >= 3) conflict.push("서로 다른 점이 많은 만큼 '내 방식이 맞다'는 고집을 내려놓는 게 가정의 복이에요.");
      tips.push("역할과 생활비 기준을 말이 아닌 글로 한 번 정리해 두면 오래 편해요.");
      tips.push("일주일에 한 번은 서로의 하루를 5분씩 들어주는 시간을 가져 보세요. 그 5분이 오래가는 부부의 비결이에요.");
      if (res.compNotes.length) tips.push("집 안 분위기에 " + res.compNotes[0].el + " 기운(소품·커튼·식물 등)을 더해 주면 서로의 기운이 한층 편안해져요.");
      else tips.push("함께 아침 산책이나 시장 보기처럼 같은 리듬을 만드는 생활 습관이 궁합을 더 좋게 만들어요.");
    } else if (rel.key === "friend") {
      strength.push("같이 있으면 웃음이 끊이지 않는 친구 조합이에요. " + dayLine + " " + compLine);
      if (bm) strength.push("특히 「" + bm.title + "」 — " + bm.desc);
      if (warnCount) conflict.push("서운해질 수 있는 지점은 「" + wm.title + "」 — " + wm.desc);
      else conflict.push("큰 부딪힘은 없지만 취향·속도 차이에서 가끔 서운함이 생길 수 있어요.");
      tips.push("서운한 게 생기면 쌓아 두지 말고 가볍게 표현해 주세요. 이 조합은 솔직할수록 더 가까워져요.");
      tips.push("같이 가고 싶은 곳·해 보고 싶은 것을 리스트로 나눠 보면 더 즐거워요.");
      if (warnCount >= 3) tips.push("앞에서는 괜찮은 척 넘기지 말고, 부탁·거절을 편하게 말하는 연습이 오래가는 우정의 열쇠예요.");
    } else {
      strength.push("일의 강점이 겹치지 않고 서로의 빈 곳을 채워 주는 동업 조합이에요. " + dayLine + " " + compLine);
      if (bm) strength.push("특히 「" + bm.title + "」 — " + bm.desc);
      if (warnCount) conflict.push("사업에서 부딪힐 수 있는 지점은 「" + wm.title + "」이에요. " + wm.desc);
      else conflict.push("돈과 역할에서 기준이 다르면 오해가 커지기 쉬워요. 기준을 먼저 맞춰 두는 게 핵심이에요.");
      if (res.dayStemRelation === "상극" && !res.dayStemCombine) conflict.push("일간 상극이라 일하는 방식이 달라 초기엔 답답할 수 있어요. 역할을 분명히 나누면 오히려 강점이 돼요.");
      tips.push("역할·지분·수익 배분을 시작 전에 글로 남겨 두세요. 숫자는 감정보다 먼저 정하는 게 최고의 궁합 비법이에요.");
      tips.push("의사결정 규칙(누가 최종 결정할지)을 정해 두면 작은 일로 다투지 않아요.");
      if (res.compNotes.length) tips.push("사무실 방향·간판·대표 색에 " + res.compNotes[0].el + " 기운을 더하면 두 사람 모두 편안함을 느껴요.");
    }
    return { strength: strength, conflict: conflict, tips: tips };
  }

  function buildCompatShareText(a, b, res) {
    var an = a.name || "나", bn = b.name || "상대방";
    var s = res.scores;
    var lines = [];
    lines.push(res.relEmoji + " " + res.relName + " 궁합 결과 — " + an + " × " + bn);
    lines.push("우리 둘 케미 " + res.total + "점! " + res.badge);
    lines.push("끌림·케미 " + s.attr + " · 대화·소통 " + s.talk + " · 현실·금전 " + s.money + " · 신뢰·배려 " + s.trust + " · 장기 지속력 " + s.last);
    var aD = a.pillars[2], bD = b.pillars[2];
    if (res.dayStemCombine) lines.push("일간 " + aD.stemHanja + "·" + bD.stemHanja + " 천간합 💞");
    else if (res.dayYukhap) lines.push("일지 " + aD.branchHanja + "·" + bD.branchHanja + " 육합 🧲");
    else lines.push("일간 " + aD.stemHanja + "·" + bD.stemHanja + " " + res.dayStemRelation);
    lines.push("👉 너도 궁금하면 여기서: https://pepboy1.github.io/smart-tools/gunghap/");
    return lines.join("\n");
  }


  /* ══════════════ 공개 API ══════════════ */
  var api = {
    VERSION: "1.0",
    YEAR_MIN: YEAR_MIN, YEAR_MAX: YEAR_MAX, YEAR_2027: YEAR_2027,
    STEMS: STEMS, STEMS_KR: STEMS_KR, STEM_EL: STEM_EL,
    BRANCHES: BRANCHES, BRANCHES_KR: BRANCHES_KR, BRANCH_EL: BRANCH_EL,
    EL_CYCLE: EL_CYCLE, EL_HANJA: EL_HANJA, TEN_GOD_ORDER: TEN_GOD_ORDER,
    REGIONS: REGIONS, RELATIONS: RELATIONS, REL_ORDER: REL_ORDER, COMPAT_AXES: COMPAT_AXES,
    JIE_NAME: JIE_NAME,
    regionOffset: regionOffset, regionName: regionName,
    solarToLunar: solarToLunar, lunarToSolar: lunarToSolar,
    lunarLeapMonth: lunarLeapMonth, lunarMonthDays: lunarMonthDays,
    daysInSolarMonth: daysInSolarMonth,
    termAbsMin: termAbsMin, fmtDateAbsMin: fmtDateAbsMin, fmtTerm: fmtTerm,
    tenGodOf: tenGodOf, godGroup: godGroup, unseong: unseong, shinsal12: shinsal12,
    computeChart: computeChart,
    analyzeCompat: analyzeCompat,
    buildCompatShareText: buildCompatShareText,
    buildSajuSummary: buildSajuSummary
  };
  global.ManSe = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
