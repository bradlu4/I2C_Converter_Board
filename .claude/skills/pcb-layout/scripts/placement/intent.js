// Placement intent of the I2C converter board. Change this file, not optimize.js, after a placement review.
// Lengths in mm, origin = lower left board corner, y up. Reasons: references/board-i2c-converter.md, sections 3 to 7.

// Fixed parts: [x, y, quarter turns counter-clockwise]. I2C connectors at the top edge (A left, B right): a bus line may be only
// about 15 mm long (2 pF for connector and track). DC jack and USB at the bottom.
const FIXED = {
  H101: [4, 76, 0], H102: [96, 76, 0], H103: [4, 4, 0], H104: [96, 4, 0],
  J502: [40.5, 76.8, 2], J504: [59.5, 76.8, 2],                    // tabs 0.4 mm from the edge
  J101: [13.5, 13.7, 0], J901: [53, 3.7, 0],
  U801: [57, 26, 2],                                                 // turned 180: ADC pins to the AFE, USB pins to J901
};

// Zones [x0, y0, x1, y1] for the part origin; the first match counts
const ZONES = [
  [/^U501$/, [47, 58, 53, 76]], [/^J501$/, [22, 58, 47, 78]], [/^J503$/, [53, 58, 78, 78]], [/^(U502|D501)$/, [18, 50, 48, 79]], [/^(U503|D503)$/, [52, 50, 82, 79]],
  [/^TP103$/, [1, 28, 10, 46]], [/^TP104$/, [90, 28, 99, 46]], [/^TP105$/, [8, 60, 25, 79]], [/^TP106$/, [75, 60, 92, 79]],
  [/^J802$/, [96, 10, 97.4, 26]],
  [/^(SW80|J80|D80|R82[1-5])/, [74, 1, 99, 26]],                     // buttons, SWD, LEDs
  [/^(U102|C10[567]|R10[678]|R11[0134])$/, [20, 1, 52, 30]],         // USB input switch
  [/^\D+1\d\d$/, [1, 1, 48, 34]],                                    // DC input
  [/^\D+2\d\d$/, [1, 12, 46, 46]],                                   // converters, away from the AFE and VREF+
  [/^\D+3\d\d$/, [1, 20, 99, 58]],
  [/^\D+40[1-5]$/, [68, 18, 99, 44]],                                // reference, near VREF+ (pin 24)
  [/^\D+4\d\d$/, [81, 30, 99, 49]],                                  // charge pump, away from the ADC pins and the nodes
  [/^\D+5\d\d$/, [1, 44, 99, 79]],
  [/^TP6/, [60, 34, 86, 60]],
  [/^(U60[134]|[RC]6[01]\d|C64\d)$/, [20, 40, 51, 79]],              // AFE of bus A
  [/^\D+6\d\d$/, [49, 40, 84, 79]],                                  // AFE of bus B
  [/^\D+7\d\d$/, [22, 36, 99, 79]],
  [/^\D+8\d\d$/, [34, 8, 99, 48]],
  [/^\D+9\d\d$/, [40, 1, 66, 14]],
];

// "Close to" pairs, grouped by target pin: 'pin': 'pin/weight/free length' (distance below the free length costs nothing)
const CLOSE = {
  // MCU supply: one capacitor per pin
  'U801.7': 'C805.1/5/1', 'U801.17': 'C806.1/5/1 C817.1/.6/5', 'U801.31': 'C807.1/5/1', 'U801.41': 'C808.1/5/1',
  'U801.69': 'C809.1/5/1', 'U801.81': 'C810.1/5/1', 'U801.88': 'C811.1/5/1', 'U801.100': 'C812.1/5/1 C818.1/.6/5',
  'U801.108': 'C813.1/5/1', 'U801.123': 'C814.1/5/1', 'U801.133': 'C815.1/5/1', 'U801.139': 'C816.1/5/1',
  'U801.45': 'C823.1/5/1', 'U801.51': 'C824.1/5/1', 'U801.57': 'C825.1/5/1 C827.1/.6/5', 'U801.63': 'C826.1/5/1',
  'U801.43': 'C801.1/6/1', 'U801.79': 'C802.1/6/1', 'U801.98': 'C803.1/6/1', 'U801.120': 'C804.1/6/1',
  'U801.3': 'C820.1/5/1 C819.1/2/3', 'U801.116': 'C822.1/5/1', 'U801.115': 'C821.1/3/2',
  'U801.25': 'C829.1/5/1 C828.1/2/3', 'U801.24': 'C831.1/6/1 C830.1/4/2 U401.6/5/4', 'U801.15': 'C834.1/3/1.5',
  'U801.13': 'Y801.1/5/2', 'U801.14': 'Y801.3/5/2', 'Y801.1': 'C832.1/4/1', 'Y801.3': 'C833.1/4/1',
  // ADC filter capacitors at the MCU pins, test points at the capacitors
  'U801.26': 'C604.1/16/1', 'U801.27': 'C614.1/16/1', 'U801.34': 'C624.1/16/1', 'U801.36': 'C634.1/16/1',
  'C604.1': 'TP601.1/2/3', 'C614.1': 'TP611.1/2/3', 'C624.1': 'TP621.1/2/3', 'C634.1': 'TP631.1/2/3',
  'U801.20': 'C841.1/2/3', 'U801.21': 'C842.1/2/3', 'U801.28': 'C843.1/2/3', 'U801.37': 'C845.1/3/2', 'U802.8': 'C844.1/4/1',
  // Reference
  'U401.4': 'C403.1/5/1 C402.1/2/2 C401.1/2/3', 'U401.6': 'C405.1/4/1 C404.1/4/1.5 D401.2/2/3',
  // Inputs: surge and damping parts at the jack, eFuses, bulk capacitor
  'J101.1': 'D101.2/2/4 U101.5/1/8', 'U101.5': 'C101.1/4/1.5 R101.1/1.5/4', 'R101.2': 'C102.1/2/2 C103.1/2/2',
  'U101.6': 'C109.1/3/2 C110.1/4/1 C108.1/.8/8', 'U101.7': 'C104.1/4/1', 'U101.9': 'R105.1/4/1',
  'U102.5': 'C105.1/4/1.5 C106.1/5/1', 'J901.A4': 'U102.5/1/10', 'U102.7': 'C107.1/4/1', 'U102.9': 'R108.1/4/1',
  // Converters: input capacitor first, then inductor, output capacitors, feedback
  'U201.12': 'C203.1/8/.8 C201.1/5/2 C202.1/5/2.5', 'U201.7': 'C205.1/8/.8 C206.1/5/2 C207.1/5/2.5',
  'U201.11': 'L201.1/8/2', 'U201.9': 'L201.2/8/2', 'U201.3': 'C204.1/5/1', 'U201.5': 'R204.1/4/1',
  'U202.11': 'C209.1/8/.8 C208.1/7/1.5', 'U202.2': 'L202.1/8/1.5', 'L202.2': 'C211.1/5/1.5 C212.1/5/2 C213.1/1/4',
  'U202.9': 'C210.1/3/1', 'U202.14': 'C211.1/1/5',
  'U203.11': 'C215.1/8/.8 C214.1/7/1.5', 'U203.2': 'L203.1/8/1.5', 'L203.2': 'C217.1/5/1.5 C218.1/5/2',
  'U203.9': 'C216.1/3/1', 'U203.5': 'R208.1/4/1 R207.2/4/1',
  'U204.9': 'C219.1/5/1', 'U204.1': 'C222.1/5/1', 'U204.8': 'C220.1/3/1', 'U204.3': 'C221.2/3/1 R210.1/4/1 R209.2/4/1',
  // VCCA, VCCB, DAC
  'U301.6': 'C301.1/5/1', 'U301.1': 'C303.1/5/1', 'U301.2': 'R303.1/4/1 R302.2/4/1 R304.1/3/1', 'R304.2': 'C302.1/2/1.5',
  'U302.6': 'C311.1/5/1', 'U302.1': 'C313.1/5/1', 'U302.2': 'R313.1/4/1 R312.2/4/1 R314.1/3/1', 'R314.2': 'C312.1/2/1.5',
  'U303.1': 'C321.1/5/1 C322.1/3/2',
  // Negative supply
  'U402.1': 'C411.1/6/1', 'U402.8': 'C412.1/6/1', 'U402.7': 'C412.2/6/1', 'U402.3': 'C413.1/6/1', 'U402.4': 'C414.1/5/1.5',
  'U402.5': 'R412.1/4/1 R411.2/4/1', 'U403.1': 'C415.1/5/1', 'U403.7': 'C416.1/4/1 R414.1/4/1 R415.1/3/2',
  'U403.3': 'R413.2/4/1', 'U403.9': 'C417.1/5/1 D412.1/1/4',
  // I2C
  'U501.2': 'C501.1/5/1', 'U501.7': 'C502.1/5/1 Q501.3/1.5/4', 'U502.14': 'C511.1/5/1', 'U503.14': 'C521.1/5/1',
  'U502.12': 'C512.1/2/2', 'U503.12': 'C522.1/2/2', 'J502.4': 'D501.2/2/5', 'J504.4': 'D503.2/2/5',
  // AFE and threshold supplies
  'U601.8': 'C641.1/7/1 C642.1/4/2', 'U601.4': 'C643.1/10/1 C644.1/4/2', 'U602.8': 'C651.1/7/1 C652.1/4/2', 'U602.4': 'C653.1/10/1 C654.1/4/2',
  'U703.4': 'C741.1/5/1 C742.1/3/2', 'U701.16': 'C702.1/5/1', 'U702.16': 'C722.1/5/1',
  // USB
  'J901.A5': 'C901.1/4/2.5 R903.1/2/4', 'J901.B5': 'C902.1/4/2.5 R904.1/2/4', 'J901.A6': 'D901.1/4/3', 'J901.A7': 'D901.2/4/3',
};

// The four AFE channels are identical: [prefix, U501 pin, op-amp input, op-amp output, comparator]
const CHANNELS = [['60', 4, 'U601.3', 'U601.1', 'U603'], ['61', 3, 'U601.5', 'U601.7', 'U604'],
  ['62', 5, 'U602.3', 'U602.1', 'U605'], ['63', 6, 'U602.5', 'U602.7', 'U606']];
for (const [n, busPin, input, output, comparator] of CHANNELS) {
  CLOSE['U501.' + busPin] = `R${n}1.1/9/2 C${n}1.1/9/2`;             // sampling point, branch < 5 mm
  CLOSE[input] = `R${n}1.2/9/1 C${n}1.2/9/1 C${n}2.1/9/1 R${n}2.1/9/1 C${n}3.1/9/1`;
  CLOSE[output] = `${comparator}.1/9/3 ${comparator}.3/9/3 R${n}3.1/5/1`;
  Object.assign(CLOSE, { [comparator + '.2']: `C${n}5.1/5/1`, [comparator + '.4']: `C${n}6.1/5/1`, [comparator + '.8']: `C${n}7.1/5/1`,
    [comparator + '.7']: `R${n}4.1/3/1`, [comparator + '.6']: `R${n}5.1/3/1` });
}

// Weight of the total length of a net; the first match counts. "exact" = shortest tree instead of the bounding box
const NET_WEIGHTS = [
  [/^(?!.*(ADC|CMP)).*(SDA|SCL)_[AB]$/, 1.5], [/3V3$/, 0.02], [/(V6|VCORE|3V8|VCC[AB])$/, 0.4], [/(3V3_AFE|AFE_VEE)$/, 0.3],
  [/(VSYS|DCIN|VBUS)$/, 0.8], [/VTH_/, 0.6], [/USB_D/, 3],
];

module.exports = (geometry) => {
  const netAt = (pin) => { const [ref, number] = pin.split('.'); return geometry[ref].pads.find((p) => p[0] === number)[5]; };
  const bus = /^(?!.*(ADC|CMP)).*(SDA|SCL)_[AB]$/;
  const nodes = new Set(CHANNELS.map((c) => netAt(c[2]))), outputs = new Set(CHANNELS.map((c) => netAt(c[3])));
  return {
    board: [100, 80],
    fixed: FIXED,
    zone: (ref) => (ZONES.find(([pattern]) => pattern.test(ref)) || [])[1],
    pairs: Object.entries(CLOSE).flatMap(([target, list]) => list.split(' ').map((item) => {
      const [pin, weight, free] = item.split('/');
      return [pin, target, Number(weight), Number(free)];
    })),
    net: (name, pins) => {
      if (nodes.has(name)) return { weight: 14, exact: true };       // high-impedance nodes
      if (outputs.has(name)) return { weight: 4, exact: true };
      if (bus.test(name)) return { weight: 5, exact: true };
      return { weight: (NET_WEIGHTS.find(([pattern]) => pattern.test(name)) || [0, pins > 10 ? 0.3 : 0.7])[1], exact: false };
    },
    // Extra room around the courtyard for tracks, per part (mm)
    margin: (ref) => (/^[RC]6\d\d/.test(ref) ? 0.06 : /^[RCDLQY]/.test(ref) ? 0.12 : 0.18),
    // Parts of the first stage: translator, AFE and comparators, without the ADC capacitors C6x4 that belong to the MCU
    isCore: (ref) => /^(U50[1-3]|J50[1-4]|D50[13]|C50[12]|U60\d|[RC]6[0-3][1-35-7]|R6[0-3]4|C6[45][1-4])$/.test(ref),
  };
};
