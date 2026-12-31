`ObjectVar.contains` now compiles to `Object.hasOwn`, so a dict state var holding a `hasOwnProperty` key no longer makes the membership check throw a TypeError in the browser.
