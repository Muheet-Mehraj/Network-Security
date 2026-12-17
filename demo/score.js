// Enumerate the 64 coalitions for exact tree-path-dependent Shapley values.
function score(raw, trees) {
  if (!/^https?:\/\//i.test(raw) || /[\s\\]/.test(raw) || raw.length>4096) throw Error()
  const u=new URL(raw)
  if (!u.hostname || u.port==='0') throw Error()
  const h=u.hostname.replace(/^www\./,'').replace(/\.+$/,'').replace(/^\[|\]$/g,'')
  const features={
    host_length:h.length, digits:(h.match(/[0-9]/g)||[]).length,
    hyphens:h.split('-').length-1, http:Number(u.protocol==='http:'),
    userinfo:Number(raw.split('/')[2].split(/[?#]/)[0].includes('@')),
    punycode:Number(h.includes('xn--'))
  }
  const x=Object.values(features)
  function visit(tree,i,mask){
    const [f,t,l,r,n,p]=tree[i]
    if(f<0) return p
    if(mask & (1<<f)) return visit(tree,x[f]<=t?l:r,mask)
    return (tree[l][4]*visit(tree,l,mask)+tree[r][4]*visit(tree,r,mask))/n
  }
  const values=Array.from({length:64},(_,mask)=>trees.reduce((v,t)=>v+visit(t,0,mask),0)/trees.length)
  const reasons=Object.keys(features).map((name,i)=>{
    let phi=0
    for(let m=0;m<64;m++) if(!(m & (1<<i))){
      const size=m.toString(2).split('1').length-1
      phi+=(values[m|(1<<i)]-values[m])/(6*[1,5,10,10,5,1][size])
    }
    return [name,phi]
  }).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))
  const risk=values[63]
  return {risk,phishing:risk>=.5,confidence:Math.max(risk,1-risk),reasons:Object.fromEntries(reasons.slice(0,3))}
}
if(typeof module!=='undefined') module.exports=score
