import{$t as e,At as t,Bt as n,C as r,Ct as i,Dt as ee,Ft as a,Gt as o,Ht as s,It as c,Lt as l,Mt as u,Nt as d,Ot as f,Rt as p,Wt as m,an as h,f as g,h as _,jt as v,kt as y,l as te,ln as b,nn as x,o as S,on as C,p as ne,t as w,vt as T,xt as E}from"./index-DyNMUixa.js";import{t as re}from"./useFormat-DsaH4f4_.js";import{r as D}from"./constants-A3XE0Q_L.js";import{t as ie}from"./LoadingSpinner-DWBhcpNV.js";import{t as ae}from"./EmptyState-DqiuXGZd.js";import{n as O,t as k}from"./inputtext-DxLYn9GX.js";import{t as A}from"./inputnumber-h1Hd7Mcf.js";import{t as j}from"./select-CvHZ4sgM.js";var M={list:()=>g.get(`/orders`),create:e=>g.post(`/orders`,e),update:(e,t)=>g.put(`/orders/${e}`,t),delete:e=>g.delete(`/orders/${e}`)},oe=E(`orders`,()=>{let e=x([]),t=x(!1),n=x(null);async function r(e,t){return(await M.update(e,t)).data.data}return{orders:e,loading:t,error:n,fetchOrders:async function(){t.value=!0,n.value=null;try{let t=await M.list();return e.value=t.data.data??[],e.value}catch(e){throw n.value=e.response?.data?.error?.message||`โหลดรายการสั่งซื้อไม่สำเร็จ`,e}finally{t.value=!1}},addOrder:async function(e){return(await M.create(e)).data.data?.id},updateOrder:r,updateStatus:async function(e,t){return r(e,{status:t})},deleteOrder:async function(t){await M.delete(t),e.value=e.value.filter(e=>e.id!==t)}}}),N=r.extend({name:`textarea`,style:`
    .p-textarea {
        font-family: inherit;
        font-feature-settings: inherit;
        font-size: 1rem;
        color: dt('textarea.color');
        background: dt('textarea.background');
        padding-block: dt('textarea.padding.y');
        padding-inline: dt('textarea.padding.x');
        border: 1px solid dt('textarea.border.color');
        transition:
            background dt('textarea.transition.duration'),
            color dt('textarea.transition.duration'),
            border-color dt('textarea.transition.duration'),
            outline-color dt('textarea.transition.duration'),
            box-shadow dt('textarea.transition.duration');
        appearance: none;
        border-radius: dt('textarea.border.radius');
        outline-color: transparent;
        box-shadow: dt('textarea.shadow');
    }

    .p-textarea:enabled:hover {
        border-color: dt('textarea.hover.border.color');
    }

    .p-textarea:enabled:focus {
        border-color: dt('textarea.focus.border.color');
        box-shadow: dt('textarea.focus.ring.shadow');
        outline: dt('textarea.focus.ring.width') dt('textarea.focus.ring.style') dt('textarea.focus.ring.color');
        outline-offset: dt('textarea.focus.ring.offset');
    }

    .p-textarea.p-invalid {
        border-color: dt('textarea.invalid.border.color');
    }

    .p-textarea.p-variant-filled {
        background: dt('textarea.filled.background');
    }

    .p-textarea.p-variant-filled:enabled:hover {
        background: dt('textarea.filled.hover.background');
    }

    .p-textarea.p-variant-filled:enabled:focus {
        background: dt('textarea.filled.focus.background');
    }

    .p-textarea:disabled {
        opacity: 1;
        background: dt('textarea.disabled.background');
        color: dt('textarea.disabled.color');
    }

    .p-textarea::placeholder {
        color: dt('textarea.placeholder.color');
    }

    .p-textarea.p-invalid::placeholder {
        color: dt('textarea.invalid.placeholder.color');
    }

    .p-textarea-fluid {
        width: 100%;
    }

    .p-textarea-resizable {
        overflow: hidden;
        resize: none;
    }

    .p-textarea-sm {
        font-size: dt('textarea.sm.font.size');
        padding-block: dt('textarea.sm.padding.y');
        padding-inline: dt('textarea.sm.padding.x');
    }

    .p-textarea-lg {
        font-size: dt('textarea.lg.font.size');
        padding-block: dt('textarea.lg.padding.y');
        padding-inline: dt('textarea.lg.padding.x');
    }
`,classes:{root:function(e){var t=e.instance,n=e.props;return[`p-textarea p-component`,{"p-filled":t.$filled,"p-textarea-resizable ":n.autoResize,"p-textarea-sm p-inputfield-sm":n.size===`small`,"p-textarea-lg p-inputfield-lg":n.size===`large`,"p-invalid":t.$invalid,"p-variant-filled":t.$variant===`filled`,"p-textarea-fluid":t.$fluid}]}}});function P(e){"@babel/helpers - typeof";return P=typeof Symbol==`function`&&typeof Symbol.iterator==`symbol`?function(e){return typeof e}:function(e){return e&&typeof Symbol==`function`&&e.constructor===Symbol&&e!==Symbol.prototype?`symbol`:typeof e},P(e)}function F(e,t){if(P(e)!=`object`||!e)return e;var n=e[Symbol.toPrimitive];if(n!==void 0){var r=n.call(e,t);if(P(r)!=`object`)return r;throw TypeError(`@@toPrimitive must return a primitive value.`)}return(t===`string`?String:Number)(e)}var I={name:`Textarea`,extends:{name:`BaseTextarea`,extends:O,props:{autoResize:Boolean},style:N,provide:function(){return{$pcTextarea:this,$parentInstance:this}}},inheritAttrs:!1,observer:null,mounted:function(){var e=this;this.autoResize&&(this.observer=new ResizeObserver(function(){requestAnimationFrame(function(){e.resize()})}),this.observer.observe(this.$el))},updated:function(){this.autoResize&&this.resize()},beforeUnmount:function(){this.observer&&this.observer.disconnect()},methods:{resize:function(){if(this.$el.offsetParent){var e=this.$el.style.height,t=parseInt(e)||0,n=this.$el.scrollHeight;t&&n<t?(this.$el.style.height=`auto`,this.$el.style.height=`${this.$el.scrollHeight}px`):(!t||n>t)&&(this.$el.style.height=`${n}px`)}},onInput:function(e){this.autoResize&&this.resize(),this.writeValue(e.target.value,e)}},computed:{attrs:function(){return n(this.ptmi(`root`,{context:{filled:this.$filled,disabled:this.disabled}}),this.formField)},dataP:function(){return T(function(e,t,n){return(t=function(e){var t=F(e,`string`);return P(t)==`symbol`?t:t+``}(t))in e?Object.defineProperty(e,t,{value:n,enumerable:!0,configurable:!0,writable:!0}):e[t]=n,e}({invalid:this.$invalid,fluid:this.$fluid,filled:this.$variant===`filled`},this.size,this.size))}}},L=[`value`,`name`,`disabled`,`aria-invalid`,`data-p`];I.render=function(e,t,r,i,ee,a){return m(),d(`textarea`,n({class:e.cx(`root`),value:e.d_value,name:e.name,disabled:e.disabled,"aria-invalid":e.invalid||void 0,"data-p":a.dataP,onInput:t[0]||=function(){return a.onInput&&a.onInput.apply(a,arguments)}},a.attrs),null,16,L)};var R={class:`orders-page`},z={class:`page-header-row`},B={class:`summary-grid`},V={class:`app-card stat-card`},H={class:`stat-value tabular-nums`},U={class:`app-card stat-card`},W={class:`stat-value tabular-nums accent`},G={class:`app-card stat-card`},K={class:`stat-value tabular-nums primary`},q={class:`filter-chips`,role:`tablist`,"aria-label":`กรองตามสถานะ`},se=[`onClick`],ce={key:0,class:`error-banner`},le={class:`flex-1`},ue={key:2,class:`app-card`},de={class:`order-top`},et={class:`order-meta`},tt={class:`badge badge-neutral`},nt={class:`order-date`},rt={class:`order-body`},it={class:`order-info`},at={class:`order-item`},ot={class:`order-store`},J={class:`order-price-box`},st={class:`order-total tabular-nums`},ct={key:0,class:`shipping-sub tabular-nums`},lt={key:0,class:`order-extra`},ut=[`onClick`],dt={key:1,class:`order-note`},en={class:`order-actions`},tn={class:`icon-actions`},nn={class:`form-row-2`},rn={class:`form-group`},an={class:`form-group`},on={class:`form-group`},sn={class:`form-group`},cn={class:`form-row-2`},ln={class:`form-group`},un={class:`form-group`},dn={class:`form-row-2`},er={class:`form-group`},tr={class:`form-group`},nr={class:`form-group`},rr={class:`dialog-footer`},Y=S(p({__name:`OnlineOrdersView`,setup(n){let r=oe(),{formatTHB:p,formatDateShortTH:g,formatDateInput:S}=re(),T=te(),E=w(),O=[`Shopee`,`Lazada`,`Grab`,`LINE MAN`,`TikTok Shop`,`อื่นๆ`],M=x(`all`),N=x(!1),P=x(null),F=x(!1),L=x({platform:`Shopee`,store_name:``,item_name:``,price:0,shipping_cost:0,status:`ordered`,date:S(new Date),tracking_number:``,note:``}),Y=y(()=>M.value===`all`?r.orders:r.orders.filter(e=>X(e.status)===M.value)),ir=y(()=>r.orders.filter(e=>X(e.status)!==`cancelled`).reduce((e,t)=>e+(t.price||0)+(t.shipping_cost||0),0)),ar=y(()=>r.orders.filter(e=>{let t=X(e.status);return t===`ordered`||t===`shipping`}).length);function X(e){let t=(e||``).trim();return t===`สั่งซื้อแล้ว`||t===`สั่งแล้ว`?`ordered`:t===`กำลังจัดส่ง`||t===`กำลังส่ง`?`shipping`:t===`ส่งถึงแล้ว`||t===`ได้รับแล้ว`?`delivered`:t===`ยกเลิก`?`cancelled`:t||`ordered`}function Z(e){let t=X(e);return D.find(e=>e.value===t)||{value:t,label:e||`สั่งแล้ว`,color:`neutral`}}function or(e){switch(e){case`warn`:return`badge-mango`;case`info`:return`badge-primary`;case`success`:return`badge-success`;case`danger`:return`badge-danger`;default:return`badge-neutral`}}function Q(){P.value=null,L.value={platform:`Shopee`,store_name:``,item_name:``,price:0,shipping_cost:0,status:`ordered`,date:S(new Date),tracking_number:``,note:``},N.value=!0}function sr(e){P.value=e,L.value={platform:e.platform||`Shopee`,store_name:e.store_name||``,item_name:e.item_name||``,price:e.price||0,shipping_cost:e.shipping_cost||0,status:X(e.status),date:e.order_date||S(new Date),tracking_number:e.tracking_number||``,note:e.note||``},N.value=!0}async function cr(){if(!L.value.store_name.trim()||!L.value.item_name.trim())T.add({severity:`warn`,summary:`กรุณากรอกข้อมูล`,detail:`โปรดระบุชื่อร้านและชื่อสินค้า`,life:3e3});else{F.value=!0;try{P.value?(await r.updateOrder(P.value.id,L.value),T.add({severity:`success`,summary:`สำเร็จ`,detail:`แก้ไขคำสั่งซื้อเรียบร้อยแล้ว`,life:2500})):(await r.addOrder(L.value),T.add({severity:`success`,summary:`สำเร็จ`,detail:`เพิ่มคำสั่งซื้อเรียบร้อยแล้ว`,life:2500})),N.value=!1,await r.fetchOrders()}catch(e){T.add({severity:`error`,summary:`ข้อผิดพลาด`,detail:e?.response?.data?.error?.message||`ไม่สามารถบันทึกคำสั่งซื้อได้`,life:3e3})}finally{F.value=!1}}}async function lr(e,t){try{await r.updateStatus(e.id,t),await r.fetchOrders(),T.add({severity:`success`,summary:`อัปเดตสถานะแล้ว`,life:2e3})}catch{T.add({severity:`error`,summary:`อัปเดตสถานะไม่สำเร็จ`,life:3e3})}}function ur(e){E.require({message:`ต้องการลบรายการ "${e.item_name}" ใช่หรือไม่?`,header:`ยืนยันการลบ`,icon:`pi pi-exclamation-triangle`,acceptLabel:`ลบรายการ`,rejectLabel:`ยกเลิก`,acceptClass:`p-button-danger`,accept:async()=>{try{await r.deleteOrder(e.id),T.add({severity:`success`,summary:`ลบสำเร็จ`,life:2e3})}catch{T.add({severity:`error`,summary:`ลบรายการไม่สำเร็จ`,life:3e3})}}})}async function dr(e){try{await navigator.clipboard.writeText(e),T.add({severity:`info`,summary:`คัดลอกเลขพัสดุแล้ว`,detail:e,life:2e3})}catch{}}async function $(){try{await r.fetchOrders()}catch{}}return s(()=>{$()}),(n,s)=>(m(),d(`div`,R,[t(`div`,z,[s[12]||=a(`<div class="header-left" data-v-5f2d42a6><div class="header-icon" data-v-5f2d42a6><i class="pi pi-shopping-bag" data-v-5f2d42a6></i></div><div data-v-5f2d42a6><h1 class="page-title" data-v-5f2d42a6>คำสั่งซื้อออนไลน์</h1><p class="page-subtitle" data-v-5f2d42a6>ติดตามรายการสั่งอาหาร/ของใช้ออนไลน์และเลขพัสดุ</p></div></div>`,1),l(h(_),{label:`เพิ่มคำสั่งซื้อ`,icon:`pi pi-plus`,onClick:Q})]),t(`div`,B,[t(`div`,V,[s[13]||=t(`span`,{class:`stat-label`},`รายการทั้งหมด`,-1),t(`strong`,H,b(h(r).orders.length)+` รายการ`,1)]),t(`div`,U,[s[14]||=t(`span`,{class:`stat-label`},`รอจัดส่ง / กำลังส่ง`,-1),t(`strong`,W,b(ar.value)+` รายการ`,1)]),t(`div`,G,[s[15]||=t(`span`,{class:`stat-label`},`ยอดสั่งซื้อรวม`,-1),t(`strong`,K,b(h(p)(ir.value)),1)])]),t(`div`,q,[t(`button`,{type:`button`,class:C([`filter-chip`,{active:M.value===`all`}]),onClick:s[0]||=e=>M.value=`all`},` ทั้งหมด (`+b(h(r).orders.length)+`) `,3),(m(!0),d(f,null,o(h(D),e=>(m(),d(`button`,{key:e.value,type:`button`,class:C([`filter-chip`,{active:M.value===e.value}]),onClick:t=>M.value=e.value},b(e.label),11,se))),128))]),h(r).error?(m(),d(`div`,ce,[s[16]||=t(`i`,{class:`pi pi-exclamation-triangle`},null,-1),t(`span`,le,b(h(r).error),1),l(h(_),{label:`ลองใหม่`,size:`small`,outlined:``,onClick:$})])):h(r).loading?(m(),v(ie,{key:1,label:`กำลังโหลดรายการคำสั่งซื้อ...`})):Y.value.length===0?(m(),d(`div`,ue,[l(ae,{icon:`pi pi-shopping-bag`,title:`ยังไม่มีรายการคำสั่งซื้อ`,message:`บันทึกรายการสั่งซื้อออนไลน์เพื่อติดตามสถานะและค่าใช้จ่ายได้ง่ายๆ`,actionLabel:`เพิ่มคำสั่งซื้อแรก`,actionIcon:`pi pi-plus`,onAction:Q})])):(m(),v(i,{key:3,name:`list-motion`,tag:`div`,class:`orders-list`},{default:e(()=>[(m(!0),d(f,null,o(Y.value,e=>(m(),d(`article`,{key:e.id,class:`app-card order-card`},[t(`div`,de,[t(`div`,et,[t(`span`,tt,b(e.platform),1),t(`span`,nt,b(h(g)(e.order_date)),1)]),t(`span`,{class:C([`badge`,or(Z(e.status).color)])},b(Z(e.status).label),3)]),t(`div`,rt,[t(`div`,it,[t(`h3`,at,b(e.item_name),1),t(`p`,ot,[s[17]||=t(`i`,{class:`pi pi-shop`},null,-1),c(` `+b(e.store_name),1)])]),t(`div`,J,[t(`strong`,st,b(h(p)((e.price||0)+(e.shipping_cost||0))),1),e.shipping_cost>0?(m(),d(`span`,ct,` ค่าส่ง `+b(h(p)(e.shipping_cost)),1)):u(``,!0)])]),e.tracking_number||e.note?(m(),d(`div`,lt,[e.tracking_number?(m(),d(`button`,{key:0,type:`button`,class:`tracking-pill`,onClick:t=>dr(e.tracking_number),title:`แตะเพื่อคัดลอกเลขพัสดุ`},[s[18]||=t(`i`,{class:`pi pi-truck`},null,-1),t(`span`,null,b(e.tracking_number),1),s[19]||=t(`i`,{class:`pi pi-copy`},null,-1)],8,ut)):u(``,!0),e.note?(m(),d(`p`,dt,b(e.note),1)):u(``,!0)])):u(``,!0),t(`div`,en,[l(h(j),{modelValue:X(e.status),options:h(D),optionLabel:`label`,optionValue:`value`,class:`status-select`,"onUpdate:modelValue":t=>lr(e,t)},null,8,[`modelValue`,`options`,`onUpdate:modelValue`]),t(`div`,tn,[l(h(_),{icon:`pi pi-pencil`,text:``,rounded:``,"aria-label":`แก้ไข`,onClick:t=>sr(e)},null,8,[`onClick`]),l(h(_),{icon:`pi pi-trash`,text:``,rounded:``,severity:`danger`,"aria-label":`ลบ`,onClick:t=>ur(e)},null,8,[`onClick`])])])]))),128))]),_:1})),l(h(ne),{visible:N.value,"onUpdate:visible":s[11]||=e=>N.value=e,header:P.value?`แก้ไขคำสั่งซื้อ`:`เพิ่มคำสั่งซื้อออนไลน์`,modal:``,style:{width:`92vw`,maxWidth:`500px`}},{default:e(()=>[t(`form`,{class:`order-form`,onSubmit:ee(cr,[`prevent`])},[t(`div`,nn,[t(`div`,rn,[s[20]||=t(`label`,{class:`form-label`},`แพลตฟอร์ม`,-1),l(h(j),{modelValue:L.value.platform,"onUpdate:modelValue":s[1]||=e=>L.value.platform=e,options:O,fluid:``},null,8,[`modelValue`])]),t(`div`,an,[s[21]||=t(`label`,{class:`form-label`},`วันที่สั่งซื้อ`,-1),l(h(k),{modelValue:L.value.date,"onUpdate:modelValue":s[2]||=e=>L.value.date=e,type:`date`,fluid:``},null,8,[`modelValue`])])]),t(`div`,on,[s[22]||=t(`label`,{class:`form-label`},`ชื่อร้านค้า *`,-1),l(h(k),{modelValue:L.value.store_name,"onUpdate:modelValue":s[3]||=e=>L.value.store_name=e,placeholder:`เช่น ร้านขนมปังโฮมเมด`,fluid:``},null,8,[`modelValue`])]),t(`div`,sn,[s[23]||=t(`label`,{class:`form-label`},`รายการสินค้า *`,-1),l(h(k),{modelValue:L.value.item_name,"onUpdate:modelValue":s[4]||=e=>L.value.item_name=e,placeholder:`เช่น แซนด์วิชอกไก่ / กาแฟเย็น`,fluid:``},null,8,[`modelValue`])]),t(`div`,cn,[t(`div`,ln,[s[24]||=t(`label`,{class:`form-label`},`ราคาสินค้า (บาท)`,-1),l(h(A),{modelValue:L.value.price,"onUpdate:modelValue":s[5]||=e=>L.value.price=e,min:0,suffix:` บาท`,fluid:``},null,8,[`modelValue`])]),t(`div`,un,[s[25]||=t(`label`,{class:`form-label`},`ค่าจัดส่ง (บาท)`,-1),l(h(A),{modelValue:L.value.shipping_cost,"onUpdate:modelValue":s[6]||=e=>L.value.shipping_cost=e,min:0,suffix:` บาท`,fluid:``},null,8,[`modelValue`])])]),t(`div`,dn,[t(`div`,er,[s[26]||=t(`label`,{class:`form-label`},`สถานะ`,-1),l(h(j),{modelValue:L.value.status,"onUpdate:modelValue":s[7]||=e=>L.value.status=e,options:h(D),optionLabel:`label`,optionValue:`value`,fluid:``},null,8,[`modelValue`,`options`])]),t(`div`,tr,[s[27]||=t(`label`,{class:`form-label`},`เลขพัสดุ (ถ้ามี)`,-1),l(h(k),{modelValue:L.value.tracking_number,"onUpdate:modelValue":s[8]||=e=>L.value.tracking_number=e,placeholder:`เช่น TH0123456`,fluid:``},null,8,[`modelValue`])])]),t(`div`,nr,[s[28]||=t(`label`,{class:`form-label`},`หมายเหตุ`,-1),l(h(I),{modelValue:L.value.note,"onUpdate:modelValue":s[9]||=e=>L.value.note=e,rows:`2`,placeholder:`รายละเอียดเพิ่มเติม...`,fluid:``},null,8,[`modelValue`])]),t(`div`,rr,[l(h(_),{type:`button`,label:`ยกเลิก`,severity:`secondary`,outlined:``,onClick:s[10]||=e=>N.value=!1}),l(h(_),{type:`submit`,label:P.value?`บันทึกการแก้ไข`:`เพิ่มคำสั่งซื้อ`,icon:`pi pi-check`,loading:F.value},null,8,[`label`,`loading`])])],32)]),_:1},8,[`visible`,`header`])]))}}),[[`__scopeId`,`data-v-5f2d42a6`]]);export{Y as default};