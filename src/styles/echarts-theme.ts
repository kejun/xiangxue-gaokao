/** All chart colors resolve from the same semantic CSS tokens as the UI. */
export function resolveChartTheme(value:any,style:CSSStyleDeclaration):any{
 if(typeof value==='string'&&/^var\(--[a-z-]+\)$/.test(value))return style.getPropertyValue(value.slice(4,-1)).trim();
 if(Array.isArray(value))return value.map(v=>resolveChartTheme(v,style));
 if(value&&typeof value==='object')return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,resolveChartTheme(v,style)]));
 return value;
}
export function chartColors(style:CSSStyleDeclaration){return ['--reach','--match','--safe','--text-tertiary'].map(t=>style.getPropertyValue(t).trim())}
