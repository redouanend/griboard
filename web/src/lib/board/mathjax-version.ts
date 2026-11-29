// MathJax reads its version from PACKAGE_VERSION, or else loads its package.json with a
// runtime require (which a bundle has not). Set it before any MathJax module is evaluated.
const g = globalThis as { PACKAGE_VERSION?: string };
g.PACKAGE_VERSION ??= "3.2.1";
export {};
