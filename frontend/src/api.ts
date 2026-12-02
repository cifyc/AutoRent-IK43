export interface Car { id:number;brand:string;model:string;category:string;city:string;seats:number;image_url:string;daily_rate_uah:string;deposit_uah:string }
export interface Session {authenticated:boolean;username?:string;is_staff?:boolean}
export interface Booking {id:number;number:string;car_title:string;starts_at:string;ends_at:string;status:string;total_uah:string;billable_days:number}
export interface Quote {available:boolean;billable_days:number;total_uah:string;deposit_uah:string}
export async function request<T>(path:string,method='GET',data?:unknown):Promise<T>{
  const csrf=document.cookie.split('; ').find(c=>c.startsWith('csrftoken='))?.slice(10)||'';
  const r=await fetch('/api/'+path,{method,credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRFToken':decodeURIComponent(csrf)},body:data===undefined?undefined:JSON.stringify(data)});
  if(r.status===204)return undefined as T;
  const v=await r.json().catch(()=>({detail:'HTTP '+r.status}));
  if(!r.ok)throw new Error(typeof v.detail==='string'?v.detail:JSON.stringify(v));
  return v as T;
}
export function listCars(filters:Record<string,string>={}):Promise<Car[]>{
  return request<Car[]>('cars/?'+new URLSearchParams(Object.entries(filters).filter(([,v])=>v.trim())).toString());
}
