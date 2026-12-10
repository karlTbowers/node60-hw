// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// Node60 architecture site (DropOut Hardware Handbook, chapter 08).
// Published from main by .github/workflows/docs.yml to https://karltbowers.github.io/node60-hw/
export default defineConfig({
	site: 'https://karltbowers.github.io',
	base: '/node60-hw',
	trailingSlash: 'always',
	integrations: [
		starlight({
			title: 'Node60',
			description:
				'Node60: open-hardware automotive power distribution node. Six protected high-side outputs with current and voltage telemetry over 10BASE-T1S.',
			social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/karlTbowers/node60-hw' }],
			editLink: { baseUrl: 'https://github.com/karlTbowers/node60-hw/edit/main/docs/' },
			lastUpdated: true,
			customCss: ['katex/dist/katex.min.css', './src/styles/custom.css'],
			sidebar: [
				{ label: 'Decision overview', link: '/' },
				{ label: 'Purpose & design basis', slug: 'requirements' },
				{ label: 'System architecture', slug: 'system' },
				{
					label: 'Subsystems',
					items: [
						{ label: 'Power entry & rails', slug: 'subsystems/power' },
						{ label: 'Compute, clock & reset', slug: 'subsystems/compute' },
						{ label: 'Watchdog & supervision', slug: 'subsystems/supervision' },
						{ label: '10BASE-T1S', slug: 'subsystems/network' },
						{ label: 'Output stage', slug: 'subsystems/outputs' },
						{ label: 'Temperature sensing', slug: 'subsystems/temperature' },
						{ label: 'Connector & harness', slug: 'subsystems/harness' },
						{
							label: 'Enclosure options',
							items: [
								{ label: 'Overview', slug: 'subsystems/enclosure' },
								{ label: 'The case, dimensioned', slug: 'subsystems/enclosure/case' },
								{ label: 'Power receptacles: RADLOK vs SurLok', slug: 'subsystems/enclosure/receptacles' },
								{ label: 'Version 1: board flipped', slug: 'subsystems/enclosure/v1' },
								{ label: 'Version 2: busbars, raised T', slug: 'subsystems/enclosure/v2' },
								{ label: 'Version 3: busbars, raised front', slug: 'subsystems/enclosure/v3' },
								{ label: 'Version 4: press-fit, raised T', slug: 'subsystems/enclosure/v4' },
								{ label: 'Version 5: press-fit, raised front', slug: 'subsystems/enclosure/v5' },
								{ label: 'Version 6: outputs on three walls', slug: 'subsystems/enclosure/v6' },
								{ label: 'Version 7: busbars, front band and T1S hood', slug: 'subsystems/enclosure/v7' },
								{ label: 'Version 8: MCU board below, T1S lowered', slug: 'subsystems/enclosure/v8' },
								{ label: 'Version 9: version 7, compact', slug: 'subsystems/enclosure/v9' },
								{ label: 'Version 10: version 7 on a 2.0 mm board', slug: 'subsystems/enclosure/v10' },
								{ label: 'Version 11: version 9 on a 2.0 mm board', slug: 'subsystems/enclosure/v11' },
								{ label: 'Version 12: version 11 on a 1.6 mm board', slug: 'subsystems/enclosure/v12' },
								{ label: 'Version 13: version 11 with RADLOK receptacles', slug: 'subsystems/enclosure/v13' },
								{ label: 'Version 14: version 11 with 3/16 × 3/4 in busbars', slug: 'subsystems/enclosure/v14' },
								{ label: 'Version 15: version 11 with 1/8 × 3/4 in busbars', slug: 'subsystems/enclosure/v15' },
							],
						},
						{ label: 'Firmware & data contract', slug: 'subsystems/firmware' },
						{ label: 'Safety, EMC & thermal', slug: 'subsystems/safety' },
					],
				},
				{
					label: 'Calculations',
					items: [{ label: 'LM74910H-Q1 input protection', slug: 'calculations/lm74910h' }],
				},
				{ label: 'Decisions', slug: 'decisions' },
				{ label: 'Component baseline', slug: 'components' },
				{ label: 'Schematic interfaces', slug: 'interfaces' },
				{ label: 'MCU pinout', slug: 'mcu-pinout' },
				{ label: 'PCB stackup & fab quotes', slug: 'pcb-fabrication' },
				{ label: 'KiCad PCB settings', slug: 'pcb-settings' },
				{ label: 'Verification gates', slug: 'verification' },
				{ label: 'Gate results', items: [{ label: 'GATE-MCU-01 package map', slug: 'validation/gate-mcu-01' }, { label: 'GATE-TMP-01 NTC layout', slug: 'validation/gate-tmp-01' }] },
				{ label: 'Source register', slug: 'sources' },
				{ label: 'Revisions', slug: 'revisions' },
			],
		}),
	],
});
