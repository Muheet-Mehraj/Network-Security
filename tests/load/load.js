import http from 'k6/http';
import {check} from 'k6';
export const options={vus:3,duration:'30s',thresholds:{http_req_failed:['rate<0.01']}};
export default function(){
 const r=http.post('http://localhost:7860/predict',JSON.stringify({url:'https://example.org/'}),{headers:{'Content-Type':'application/json'}});
 check(r,{'prediction':r=>r.status===200 && r.json('confidence')>=0.5});
}
