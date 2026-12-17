const suffixes = typeof module === 'undefined' ? window.tldts : require('./tldts.js')
const brands = {
  Microsoft: ['microsoft.com','microsoftonline.com','microsoft.co.uk','microsoft.net','live.com','outlook.com'],
  Google: ['google.com','google.co.uk','google.co.in','google.de','google.fr','google.ca','google.com.au','google.org','google.dev'],
  Apple: ['apple.com','icloud.com'], PayPal: ['paypal.com','paypal.me','paypal.co.uk'],
  Amazon: ['amazon.com','amazon.co.uk','amazon.de','amazon.in','amazon.ca','amazon.com.au','amazon.fr','amazon.co.jp','amazonaws.com'],
  GitHub: ['github.com','github.blog','github.dev'], Facebook: ['facebook.com','fb.com'],
  Netflix: ['netflix.com'], Dropbox: ['dropbox.com'], Instagram: ['instagram.com']
}
function inspectURL(raw) {
  const u=new URL(raw)
  const host=u.hostname.replace(/\.+$/,'')
  const info=suffixes.parse(host,{allowPrivateDomains:true})
  const domain=info.domain || host
  const example=host.endsWith('.example')
  const kind=info.isIp?'IP address':example?'Example domain':!info.domain?'Host':
    info.isPrivate?'Hosted site':info.isIcann?'Registrable domain':'Estimated domain'
  const warnings=[]
  const tokens=host.split(/[.-]/).map(s=>s.replace(/0/g,'o').replace(/1/g,'l').replace(/3/g,'e').replace(/5/g,'s'))
  for(const [brand,known] of Object.entries(brands)){
    if(known.includes(domain)) continue
    if(tokens.some(t=>t===brand.toLowerCase())){
      warnings.push('This address resembles '+brand+', but '+domain+' is outside our list of known '+brand+' domains. Open '+known[0]+' directly to verify.')
    }
  }
  if(u.username || u.password) warnings.push('Text before @ is sign-in information. The destination comes after @.')
  if(example) warnings.push('The .example ending is reserved for demonstrations.')
  return {host,domain,kind,warnings,https:u.protocol==='https:'}
}
if(typeof module!=='undefined') module.exports=inspectURL
