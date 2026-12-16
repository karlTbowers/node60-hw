// What differs between the 3D case pages. wrap-mockups.mjs fills node60-case.html once for each entry and writes it as
// <file>.html. Words only: every number in {braces} comes from the model's own facts (public/models/<file>.json,
// written by mechanical/export_web.py), and so do the tables the page fills in.
//   lower/upper  names of the pieces (as in the model file); walls: everything the Walls button hides
//   motion       how each piece moves as the Assembly slider goes 0 to 1: [time, mm north of home, mm above home]
const THREE = {
	file: 'node60-case',
	name: 'Three pieces',
	title: 'Node60 Case Model',
	h1: 'Node60 case, current CAD model',
	kind: 'Tub, north panel and lid',
	walls: ['tub', 'northpanel'], upper: 'lid', upperLabel: 'Lid', lowerLabel: 'Walls', north: 'north panel',
	note: '<b>Work in progress, not ready to make.</b> This is the Fusion model as it stands. It is the case decided in DEC-032, round the board and placement of enclosure version 15 (DEC-025). The <a href="node60-enclosure.html">enclosure options mockup</a> and the drawings on the enclosure pages show version 15\'s placement with the 3 mm walls it assumed, 237.7 × 117 mm outside; this case keeps that inside and adds material outside it.',
	motion: {
		board: [[0, '{board}', 110], [0.3, '{board}', 0], [0.5, 0, 0]],
		northpanel: [[0.5, 70, 0], [0.75, 0, 0]],
		upper: [[0, 0, 140], [0.75, 0, 140], [1, 0, 0]],
	},
	assembly: [
		'Board: lowered {board} mm north of its place, then slid south so the six output connectors pass through the front wall.',
		'North panel: slid {panel} mm south onto the two T1S connectors, then screwed to the wall ends and the floor\'s edge.',
		'Lid: lowered onto the walls and the panel; its lip locates it, then the screws go in.',
	],
	joint: [
		'The front wall and the north panel are as thick as their connectors are long, so the connector ends sit flush with the outside.',
		'A lip under the lid drops inside the side walls and the north panel and locates it before the screws go in.',
		'Where the lid\'s seat climbs to the raised band and to the T1S hood, wall and lid slope, so one O-ring groove runs all the way round and the lid screws squeeze it.',
	],
	openTitle: 'Not designed yet',
	open: [
		'Any seal between the north panel and the tub: the two meet metal to metal. This is the case\'s weak point.',
		'The O-ring itself: no supplier is chosen for a loop this size.',
		'The screws, a vent and how the case is mounted in the vehicle.',
		'The connector flange screws through the thick walls.',
	],
};

const NOTE = (k) => `<b>One of five two-piece designs, none chosen.</b> It holds the same board as the <a href="node60-case.html">three-piece case</a> and is the same size outside. It has not been printed, put together or leak tested. The Fusion design is ${k}.`;
const BOARD_SLID = 'Board: lowered {board} mm north of its place, then slid south so the six output connectors pass through the front wall.';
const BOARD_DOWN = 'Board: lowered straight into the tray.';

export const pages = [
	THREE,
	{
		file: 'node60-two-piece-1',
		name: '1 Sliding cover',
		title: 'Node60 Two-Piece Case 1: Sliding Cover',
		h1: 'Two-piece case 1: sliding cover',
		kind: 'Tub and cover, sealed by an O-ring',
		walls: ['tub'], upper: 'cover', upperLabel: 'Cover', lowerLabel: 'Tub', sealLabel: 'O-ring', north: 'north wall',
		note: NOTE('node60-two-piece-cover'),
		motion: {
			board: [[0, '{board}', 110], [0.3, '{board}', 0], [0.5, 0, 0]],
			upper: [[0, '{panel}', 170], [0.5, '{panel}', 170], [0.8, '{panel}', '{ride}'], [0.94, 0, '{ride}'], [1, 0, 0]],
		},
		assembly: [
			BOARD_SLID,
			'Cover: lowered {panel} mm north of its place and slid south onto the two T1S connectors, held {ride} mm high so it clears the O-ring.',
			'Screws through the north wall pull the cover home, then the screws on top pull it down the last {ride} mm.',
		],
		joint: [
			'The lid and the north wall are one piece, so the only joint is between cover and tub.',
			'One O-ring runs over the walls, down the tub\'s north face and across a small rib on the floor\'s edge. It is squeezed all the way round.',
			'The connector seals are squeezed face-on, as on the three-piece case.',
		],
		openTitle: 'Still open',
		open: [
			'Holding the cover {ride} mm high while it slides needs two loose strips or a simple tool.',
			'The last {ride} mm down drags the O-ring\'s floor run and the T1S seals by that much.',
			'Between the side blocks, the board\'s north edge rests on nothing.',
		],
	},
	{
		file: 'node60-two-piece-2',
		name: '2 Clamshell',
		title: 'Node60 Two-Piece Case 2: Clamshell',
		h1: 'Two-piece case 2: clamshell',
		kind: 'Tray and shell, sealed by an O-ring',
		walls: ['tray'], upper: 'shell', upperLabel: 'Shell', lowerLabel: 'Tray', sealLabel: 'O-ring', north: 'north wall',
		note: NOTE('node60-two-piece-clamshell'),
		motion: { board: [[0, 0, 110], [0.4, 0, 0]], upper: [[0, 0, 150], [0.45, 0, 150], [1, 0, 0]] },
		assembly: [BOARD_DOWN, 'Shell: lowered straight over the board and the connectors; two pins locate it.', 'All the screws go in from the top.'],
		joint: [
			'One flat joint at the height of the output cutouts\' lower edges, so every cutout is open at the bottom and the shell comes straight down.',
			'One flat O-ring.',
		],
		openTitle: 'What is wrong with it',
		open: [
			'Nothing presses on the O-ring under the eight connectors, so it cannot seal there without a dab of sealant at each cutout\'s corners.',
			'The shell rubs the connectors\' rubber seals 20 mm on its way down, while they are squeezed.',
		],
	},
	{
		file: 'node60-two-piece-3',
		name: '3 Wedge',
		title: 'Node60 Two-Piece Case 3: Wedge',
		h1: 'Two-piece case 3: wedge',
		kind: 'Tub and cover, sealed by one bead of silicone',
		walls: ['tub'], upper: 'cover', upperLabel: 'Cover', lowerLabel: 'Tub', sealLabel: 'Silicone', north: 'north wall',
		note: NOTE('node60-two-piece-wedge'),
		motion: {
			board: [[0, '{board}', 110], [0.3, '{board}', 0], [0.5, 0, 0]],
			upper: [[0, '{panel}', 170], [0.5, '{panel}', 170], [0.8, '{panel}', 0], [1, 0, 0]],
		},
		assembly: [
			BOARD_SLID,
			'A bead of silicone is laid on the tub\'s top and round its north face.',
			'Cover: lowered {panel} mm north of its place and slid south. The sloping joint closes all along at once, and the north wall closes with it.',
			'Screws through the north wall, then the ones on top.',
		],
		joint: [
			'The tub\'s whole top is one plane that falls 14° to the north, so sliding the cover south closes the gap.',
			'Metal meets metal and the silicone fills what is left. There is no groove.',
			'The front wall stands up as a step in front of the cover\'s edge.',
			'The connector seals are squeezed face-on, as on the three-piece case.',
		],
		openTitle: 'Still open',
		open: [
			'The cover slides its last 10 mm or so on wet silicone, which could wipe the bead along the front. That needs a trial.',
			'Opening the case again means cutting the silicone.',
			'Between the side blocks, the board\'s north edge rests on nothing.',
		],
	},
	{
		file: 'node60-two-piece-4',
		name: '4 Sealed clamshell',
		title: 'Node60 Two-Piece Case 4: Sealed Clamshell',
		h1: 'Two-piece case 4: sealed clamshell',
		kind: 'Tray and shell, sealed by silicone',
		walls: ['tray'], upper: 'shell', upperLabel: 'Shell', lowerLabel: 'Tray', sealLabel: 'Silicone', north: 'north wall',
		note: NOTE('node60-two-piece-sealed-clamshell'),
		motion: { board: [[0, 0, 110], [0.4, 0, 0]], upper: [[0, 0, 150], [0.45, 0, 150], [0.96, 0, 0]] },
		assembly: [
			BOARD_DOWN,
			'A bead of silicone is laid on the tray\'s rim, turned outward on both sides of every connector.',
			'Shell: lowered straight over the board and the connectors, then screwed down from the top.',
			'A ring of silicone is laid round each of the eight connectors from outside.',
		],
		joint: [
			'One flat joint, metal to metal, with silicone filling what is left.',
			'The rings cross the joint and seal where the clamshell\'s O-ring could not: round the connectors.',
			'The rings at the two T1S connectors stop 3.6 mm short of the wall\'s face, or the silicone would run into the plug\'s opening.',
		],
		openTitle: 'Still open',
		open: [
			'Whether silicone sticks to the connectors\' plastic. That needs a test.',
			'Eight rings to lay by hand, on two faces.',
			'Opening the case again means cutting the silicone.',
		],
	},
	{
		file: 'node60-two-piece-5',
		name: '5 Wedge with O-ring',
		title: 'Node60 Two-Piece Case 5: Wedge with O-ring',
		h1: 'Two-piece case 5: wedge with O-ring',
		kind: 'Tub and cover, sealed by an O-ring',
		walls: ['tub'], upper: 'cover', upperLabel: 'Cover', lowerLabel: 'Tub', sealLabel: 'O-ring', north: 'north wall',
		note: NOTE('node60-two-piece-wedge-oring'),
		motion: {
			board: [[0, '{board}', 110], [0.3, '{board}', 0], [0.5, 0, 0]],
			upper: [[0, '{panel}', 170], [0.5, '{panel}', 170], [0.8, '{panel}', 0], [1, 0, 0]],
		},
		assembly: [
			BOARD_SLID,
			'The O-ring goes into its groove on the tub\'s top and round its north face.',
			'Cover: lowered {panel} mm north of its place and slid south. It clears the O-ring until the last 2 to 3.4 mm, then squeezes it as the slope closes.',
			'Screws through the north wall pull it home, then the ones on top.',
		],
		joint: [
			'The tub\'s top falls to the north, so sliding the cover south closes the gap: nothing has to hold the cover up on the way.',
			'The fall is 14° over the front half and 9° behind it. The gentler end leaves the O-ring room to turn down the north face.',
			'One O-ring, squeezed all the way round. Metal beside it stops the cover.',
			'The front wall stands up as a step in front of the cover\'s edge.',
			'It opens again with the screws.',
		],
		openTitle: 'Still open',
		open: [
			'The cover drags the O-ring sideways along the front for its last 2 mm. The groove holds it there, but that needs a trial.',
			'The O-ring itself: no supplier is chosen for a loop this size.',
			'Between the side blocks, the board\'s north edge rests on nothing.',
		],
	},
];
