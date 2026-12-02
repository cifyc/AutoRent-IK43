import {useEffect,useState,type FormEvent} from 'react';
import {listCars,request,type Car,type Booking,type Session,type Quote} from '../api';
import {CarCard} from '../components/CarCard';
const states:Record<string,string>={confirmed:'Підтверджено',active:'Активна',completed:'Завершена',cancelled:'Скасована'};
const format=(v:string)=>new Date(v).toLocaleString('uk-UA',{timeZone:'Europe/Kyiv'});
export function Catalog(){
 const [filters,F]=useState({city:'',category:'',search:'',min_price:'',max_price:''});
 const [cars,C]=useState<Car[]>([]),[session,S]=useState<Session>({authenticated:false});
 const [bookings,B]=useState<Booking[]>([]),[favorites,V]=useState<Car[]>([]);
 const [register,R]=useState(false),[name,N]=useState(''),[email,E]=useState(''),[phone,P]=useState(''),[password,W]=useState('');
 const [carId,I]=useState<number|null>(null),[start,A]=useState(''),[end,Z]=useState(''),[dateFilter,D]=useState(false);
 const [quote,Q]=useState<Quote|null>(null),[terms,T]=useState(false),[error,X]=useState(''),[notice,M]=useState(''),[busy,U]=useState(false);
 const [staffId,J]=useState(''),[reason,H]=useState(''),[maintenance,K]=useState('');
 function period(){if(!start||!end)throw new Error('Вкажіть дати оренди.');return {starts_at:new Date(start).toISOString(),ends_at:new Date(end).toISOString()}}
 async function loadCars(){C(await listCars({...filters,...(dateFilter&&start&&end?period():{})}))}
 async function refresh(s:Session){if(s.authenticated){const [b,f]=await Promise.all([request<Booking[]>('bookings/my/'),request<Car[]>('favorites/')]);B(b);V(f)}else{B([]);V([])}}
 async function run(fn:()=>Promise<void>){U(true);X('');M('');try{await fn()}catch(e){X(e instanceof Error?e.message:String(e))}finally{U(false)}}
 useEffect(()=>{request<Session>('session/').then(s=>{S(s);return refresh(s)}).catch(e=>X(e.message));listCars().then(C).catch(e=>X(e.message))},[]);
 useEffect(()=>Q(null),[carId,start,end]);
 function auth(e:FormEvent){e.preventDefault();void run(async()=>{const s=await request<Session>(register?'register/':'login/','POST',{username:name,password,...(register?{email,phone}:{})});S(s);W('');await refresh(s)})}
 return <main className="layout"><header><span className="eyebrow">ІК-43 · AUTORENT</span><h1>AutoRent</h1><p>Оренда автомобілів — каталог, доступність, ціна і бронювання.</p></header>
 {error&&<p role="alert" className="message">{error}</p>}{notice&&<p role="status" className="message">{notice}</p>}
 <section className="panel"><h2>Обліковий запис</h2>{session.authenticated?<><p>Вітаємо, {session.username}!</p><button disabled={busy} onClick={()=>void run(async()=>{const s=await request<Session>('logout/','POST');S(s);R(false);await refresh(s)})}>Вийти</button></>:<form onSubmit={auth}>
 <label>Ім’я користувача<input value={name} required autoComplete="username" onChange={e=>N(e.target.value)}/></label>
 {register&&<><label>Email<input type="email" value={email} required onChange={e=>E(e.target.value)}/></label><label>Телефон<input type="tel" value={phone} required onChange={e=>P(e.target.value)}/></label></>}
 <label>Пароль<input type="password" required value={password} onChange={e=>W(e.target.value)} autoComplete={register?'new-password':'current-password'}/></label>
 <button disabled={busy}>{register?'Зареєструватися':'Увійти'}</button><button type="button" onClick={()=>R(!register)}>{register?'До входу':'Створити обліковий запис'}</button></form>}</section>
 <section className="panel"><h2>Пошук</h2><div className="fields">{Object.entries({city:'Місто',category:'Клас',search:'Марка або модель',min_price:'Ціна від, грн',max_price:'Ціна до, грн'}).map(([key,label])=><label key={key}>{label}<input type={key.includes('price')?'number':'text'} min="0" value={filters[key as keyof typeof filters]} onChange={e=>F({...filters,[key]:e.target.value})}/></label>)}
 <label>Початок оренди (час пристрою)<input type="datetime-local" value={start} onChange={e=>A(e.target.value)}/></label><label>Кінець оренди (час пристрою)<input type="datetime-local" value={end} onChange={e=>Z(e.target.value)}/></label>
 <label className="check"><input type="checkbox" checked={dateFilter} onChange={e=>D(e.target.checked)}/>Тільки доступні автомобілі</label></div><button disabled={busy} onClick={()=>void run(loadCars)}>Знайти</button></section>
 {cars.length?<div className="cards">{cars.map(c=><div key={c.id}><CarCard car={c}/><button onClick={()=>{I(c.id);M('Обрано '+c.brand+' '+c.model)}}>Обрати {c.brand} {c.model}</button>{session.authenticated&&<button disabled={busy} onClick={()=>void run(async()=>{await request('favorites/'+c.id+'/',favorites.some(f=>f.id===c.id)?'DELETE':'POST');await refresh(session)})}>{favorites.some(f=>f.id===c.id)?'Прибрати з обраного':'До обраного'}</button>}</div>)}</div>:<p>Автомобілів за цими умовами немає.</p>}
 <section className="panel"><h2>Бронювання</h2><label>Автомобіль<select value={carId??''} onChange={e=>I(e.target.value?Number(e.target.value):null)}><option value="">Оберіть авто</option>{cars.map(c=><option key={c.id} value={c.id}>{c.brand} {c.model}</option>)}</select></label>
 <button disabled={busy||carId===null} onClick={()=>void run(async()=>Q(await request<Quote>('cars/'+carId+'/quote/?'+new URLSearchParams(period()))))}>Перевірити доступність і ціну</button>
 {quote&&<p>{quote.available?'Доступний':'Недоступний'} · {quote.billable_days} діб · {quote.total_uah} грн · застава {quote.deposit_uah} грн</p>}
 <label className="check"><input type="checkbox" checked={terms} onChange={e=>T(e.target.checked)}/>Приймаю умови оренди: неповна доба оплачується як повна, скасування не пізніше ніж за 24 години.</label>
 <button disabled={busy||!session.authenticated||!terms||carId===null||!quote?.available} onClick={()=>void run(async()=>{const b=await request<Booking>('bookings/','POST',{car_id:carId,...period(),terms_accepted:terms});M('Бронювання '+b.number+' створено');Q(null);T(false);await refresh(session)})}>Підтвердити бронювання</button>{!session.authenticated&&<p>Для бронювання увійдіть.</p>}</section>
 {session.authenticated&&<><section className="panel"><h2>Обране</h2>{favorites.length?favorites.map(c=><p key={c.id}>{c.brand} {c.model} <button disabled={busy} onClick={()=>void run(async()=>{await request('favorites/'+c.id+'/','DELETE');await refresh(session)})}>Видалити</button></p>):<p>Список порожній.</p>}</section>
 <section className="panel"><h2>Мої бронювання</h2>{bookings.length?bookings.map(b=><article key={b.id} className="rental"><strong>#{b.id} · {b.car_title}</strong><p>{format(b.starts_at)} — {format(b.ends_at)} · {states[b.status]} · {b.total_uah} грн</p>{b.status==='confirmed'&&<button disabled={busy} onClick={()=>void run(async()=>{await request('bookings/'+b.id+'/cancel/','POST');await refresh(session);M('Бронювання скасовано')})}>Скасувати</button>}{b.status==='completed'&&<button disabled={busy} onClick={()=>{const v=window.prompt('Оцінка від 1 до 5');if(v!==null)void run(async()=>{await request('bookings/'+b.id+'/review/','POST',{rating:Number(v)});M('Оцінку збережено')})}}>Оцінити</button>}</article>):<p>Бронювань немає.</p>}</section></>}
 {session.is_staff&&<section className="panel"><h2>Менеджер</h2><p>Ідентифікатори доступні в адмінпанелі Django за наявності дозволу.</p><label>ID бронювання<input type="number" value={staffId} onChange={e=>J(e.target.value)}/></label><label>Причина<input value={reason} onChange={e=>H(e.target.value)}/></label>{Object.entries({activate:'Видати',complete:'Повернути','manager-cancel':'Скасувати менеджером'}).map(([action,label])=><button key={action} disabled={busy||!staffId} onClick={()=>void run(async()=>{await request('bookings/'+staffId+'/'+action+'/','POST',{reason});M('Статус змінено');await refresh(session)})}>{label}</button>)}
 <h3>Техобслуговування</h3><label>ID автомобіля<input type="number" value={maintenance} onChange={e=>K(e.target.value)}/></label><button disabled={busy||!maintenance} onClick={()=>void run(async()=>{await request('maintenance/','POST',{car_id:Number(maintenance),...period(),reason});M('Інтервал ТО створено')})}>Заблокувати період (дати вище)</button></section>}
 <footer>Смакота Іван · Перець Єгор · ІК-43</footer></main>
}
