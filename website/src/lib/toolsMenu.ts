// Every tool the site leads to, in one list: the nav's Tools menu and the /tools page both read it.
// `key` matches a card from /api/me/tools (functions/_lib/tools.ts), which says whether this
// account may open it; `staff` items show only to the owner and managers. Studio tools run on the
// owner's computer (py -3.12 -m sketch_claude serve), so their links are to 127.0.0.1.

export interface ToolLink { key: string; label: string; to: string; blurb: string; external?: boolean; fullPage?: boolean; staff?: boolean }
export interface ToolGroup { title: string; staff?: boolean; items: ToolLink[] }

const STUDIO = "http://127.0.0.1:8767";

export const TOOL_GROUPS: ToolGroup[] = [
  {
    title: "Free calculators",
    items: [
      { key: "geodesic", label: "Geodesic dome calculator", to: "/tools/geodesic-dome-calculator", blurb: "1V to 6V: every strut, hub and panel for your floor." },
      { key: "chordfactors", label: "Chord factors", to: "/tools/chord-factors", blurb: "Every frequency's strut factors on one printable sheet." },
      { key: "cutangles", label: "Cut angles", to: "/tools/dome-cut-angles", blurb: "Hub bends, panel corners, hubless compound cuts." },
      { key: "domebox", label: "Dome or box?", to: "/tools/dome-vs-box", blurb: "Same floor, two shapes: how much less skin a dome needs." },
      { key: "domecost", label: "Dome cost", to: "/tools/dome-cost-calculator", blurb: "A dome cabin's materials, line by line, at your prices." },
      { key: "zome", label: "Zome calculator", to: "/tools/zome-calculator", blurb: "One strut length: directions, pitch, panels, floor." },
      { key: "calculator", label: "Wedge calculator", to: "/calculator", blurb: "What each split keeps of a log, at your kerf." },
    ],
  },
  {
    title: "Design and build",
    items: [
      { key: "domesketch", label: "Dome Sketch", to: "/sketch", blurb: "Design a framed-panel dome in 3-D and get its build pack." },
      { key: "wedgebuilder", label: "Wedge Builder", to: "/software#wedge-builder", blurb: "A cut list for your own wedge dome and logs." },
      { key: "portal", label: "The Portal", to: "/portal", blurb: "Every tool as a place in one 3-D world, and a game of dome know-how." },
    ],
  },
  {
    title: "Yours",
    items: [
      { key: "mylinks", label: "My Links", to: "/mylinks", blurb: "The tools your account can open, and your build packs." },
      { key: "trial", label: "Software trial", to: "/software", blurb: "Try each tool before you buy it." },
      { key: "episodes", label: "Episodes", to: "/episodes", blurb: "Level With Me: the dome's own series." },
      { key: "films", label: "Films", to: "/films", blurb: "Every other film, free to watch." },
    ],
  },
  {
    title: "Website studio (awaiting activation)",
    staff: true,
    items: [
      { key: "cloud-director", label: "Episode Director · website", to: "/admin/production/director", blurb: "Cloud edition awaiting compute activation.", fullPage: true, staff: true },
      { key: "cloud-season", label: "Season room · website", to: "/admin/production/season", blurb: "Cloud edition awaiting compute activation.", fullPage: true, staff: true },
      { key: "cloud-modeller", label: "Modeller · website", to: "/admin/production/", blurb: "Cloud edition awaiting compute activation.", fullPage: true, staff: true },
      { key: "cloud-lessons", label: "Lesson Studio · website", to: "/admin/production/lesson?lesson=2v", blurb: "Cloud edition awaiting compute activation.", fullPage: true, staff: true },
    ],
  },
  {
    title: "The studio (owner)",
    staff: true,
    items: [
      { key: "admintools", label: "Tools and releases", to: "/admin/tools", blurb: "Staging, promote to live, the build-pack queue.", staff: true },
      { key: "director", label: "Episode Director", to: `${STUDIO}/director`, blurb: "Edit and render episodes.", external: true, staff: true },
      { key: "season", label: "Season room", to: `${STUDIO}/season`, blurb: "The season's episodes and threads.", external: true, staff: true },
      { key: "modeller", label: "Modeller (full)", to: `${STUDIO}/`, blurb: "Every setting, plan sets and showcase renders.", external: true, staff: true },
      { key: "lessons", label: "Lesson Studio", to: `${STUDIO}/lesson?lesson=2v`, blurb: "Lesson films on the web engine.", external: true, staff: true },
    ],
  },
];
