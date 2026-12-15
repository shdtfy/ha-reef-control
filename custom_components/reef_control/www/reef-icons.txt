// Reef Control dashboard icons. Original 24 x 24 paths.
(() => {
  const icons = new Map([
    ["icp", {
      keywords: ["Reef ICP", "Labor", "Analyse", "Kolben"],
      path: "M8 2H16V4H15V9L21.6 19A2 2 0 0 1 20 22H4A2 2 0 0 1 2.4 19L9 9V4H8Z M11 4V9.6L8 14Q10 13 12 14T16 14L13 9.6V4Z M9 17A1.3 1.3 0 1 0 9 19.6A1.3 1.3 0 1 0 9 17 M14 16A1 1 0 1 0 14 18A1 1 0 1 0 14 16"
    }],
    ["control", {
      keywords: ["Reef Control", "Aquarium", "Fisch", "Steuerung"],
      path: "M3 2H21Q23 2 23 4V16Q23 18 21 18H14V20H18V22H6V20H10V18H3Q1 18 1 16V4Q1 2 3 2Z M3 4V16H21V4Z M5 6.5L9 9Q14 3 19.5 10Q14 17 9 11L5 13.5Z M15.5 8.5A1 1 0 1 0 15.5 10.5A1 1 0 1 0 15.5 8.5"
    }],
    ["measurements", {
      keywords: ["Manuelle Messwerte", "Messbuch", "Wasserwerte", "Messungen", "Verlauf"],
      path: "M5 4H8V7H16V4H19Q21 4 21 6V21Q21 23 19 23H5Q3 23 3 21V6Q3 4 5 4Z M5 16L6.5 17.5L10 14L13 17L19 11L17.5 9.5L13 14L10 11Z M9 3H10A2 2 0 0 1 14 3H15V5H9Z"
    }]
  ]);
  window.customIcons ??= {};
  window.customIcons.reef ??= {
    getIcon: async name => ({ path: icons.get(name)?.path ?? "", viewBox: "0 0 24 24" }),
    getIconList: async () => Array.from(icons, ([name, item]) => ({ name, keywords: [...item.keywords] }))
  };
})();
