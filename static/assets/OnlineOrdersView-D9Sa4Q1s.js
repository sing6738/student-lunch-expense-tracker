import{An as e,Kn as t,Nt as n,Qt as r,Sn as i,Vn as a,a as o,an as s,bn as c,cn as l,dn as u,dr as d,gn as f,in as p,ln as m,mr as h,nn as g,rn as ee,t as _,tn as v,un as y,vn as b}from"./_plugin-vue_export-helper-D8TN_X3W.js";import{D as x,f as S,l as C,o as w,t as te,u as ne,x as T}from"./index-DheeywwO.js";import{t as E}from"./useFormat-DsaH4f4_.js";import{r as D}from"./constants-RjaGQoXn.js";import{t as O}from"./inputnumber-CcSWv_I0.js";import{n as k,t as A}from"./inputtext-DWVipFqt.js";import{t as j}from"./select-EWinTMRO.js";import{t as M}from"./LoadingSpinner-BCzf2QtA.js";import{t as re}from"./EmptyState-BzgN_oEi.js";var N={list:()=>C.get(`/orders`),create:e=>C.post(`/orders`,e),update:(e,t)=>C.put(`/orders/${e}`,t),delete:e=>C.delete(`/orders/${e}`)},ie=T(`orders`,()=>{let e=a([]),t=a(!1),n=a(null);async function r(){t.value=!0,n.value=null;try{let t=await N.list();return e.value=t.data.data??[],e.value}catch(e){throw n.value=e.response?.data?.error?.message||`โหลดรายการสั่งซื้อไม่สำเร็จ`,e}finally{t.value=!1}}async function i(e){return(await N.create(e)).data.data?.id}async function o(e,t){return(await N.update(e,t)).data.data}async function s(e,t){return o(e,{status:t})}async function c(t){await N.delete(t),e.value=e.value.filter(e=>e.id!==t)}return{orders:e,loading:t,error:n,fetchOrders:r,addOrder:i,updateOrder:o,updateStatus:s,deleteOrder:c}}),P=o.extend({name:`textarea`,style:`
    .p-textarea {
        font-weight: dt('textarea.font.weight');
        font-size: dt('textarea.font.size');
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
`,classes:{root:function(e){var t=e.instance,n=e.props;return[`p-textarea p-component`,{"p-filled":t.$filled,"p-textarea-resizable ":n.autoResize,"p-textarea-sm p-inputfield-sm":n.size===`small`,"p-textarea-lg p-inputfield-lg":n.size===`large`,"p-invalid":t.$invalid,"p-variant-filled":t.$variant===`filled`,"p-textarea-fluid":t.$fluid}]}}}),F={name:`BaseTextarea`,extends:k,props:{autoResize:Boolean},style:P,provide:function(){return{$pcTextarea:this,$parentInstance:this}}};function I(e){"@babel/helpers - typeof";return I=typeof Symbol==`function`&&typeof Symbol.iterator==`symbol`?function(e){return typeof e}:function(e){return e&&typeof Symbol==`function`&&e.constructor===Symbol&&e!==Symbol.prototype?`symbol`:typeof e},I(e)}function L(e,t,n){return(t=R(t))in e?Object.defineProperty(e,t,{value:n,enumerable:!0,configurable:!0,writable:!0}):e[t]=n,e}function R(e){var t=z(e,`string`);return I(t)==`symbol`?t:t+``}function z(e,t){if(I(e)!=`object`||!e)return e;var n=e[Symbol.toPrimitive];if(n!==void 0){var r=n.call(e,t);if(I(r)!=`object`)return r;throw TypeError(`@@toPrimitive must return a primitive value.`)}return(t===`string`?String:Number)(e)}var B={name:`Textarea`,extends:F,inheritAttrs:!1,observer:null,mounted:function(){var e=this;this.autoResize&&(this.observer=new ResizeObserver(function(){requestAnimationFrame(function(){e.resize()})}),this.observer.observe(this.$el))},updated:function(){this.autoResize&&this.resize()},beforeUnmount:function(){this.observer&&this.observer.disconnect()},methods:{resize:function(){if(this.$el.offsetParent){var e=this.$el.style.height,t=parseInt(e)||0,n=this.$el.scrollHeight;t&&n<t?(this.$el.style.height=`auto`,this.$el.style.height=`${this.$el.scrollHeight}px`):(!t||n>t)&&(this.$el.style.height=`${n}px`)}},onInput:function(e){this.autoResize&&this.resize(),this.writeValue(e.target.value,e)}},computed:{attrs:function(){return f(this.ptmi(`root`,{context:{filled:this.$filled,disabled:this.disabled}}),this.formField)},dataP:function(){return n(L({invalid:this.$invalid,fluid:this.$fluid,filled:this.$variant===`filled`},this.size,this.size))}}},V=[`value`,`name`,`disabled`,`aria-invalid`,`data-p`];function H(e,t,n,r,i,a){return c(),s(`textarea`,f({class:e.cx(`root`),value:e.d_value,name:e.name,disabled:e.disabled,"aria-invalid":e.invalid||void 0,"data-p":a.dataP,onInput:t[0]||=function(){return a.onInput&&a.onInput.apply(a,arguments)}},a.attrs),null,16,V)}B.render=H;var U={class:`orders-page`},W={class:`page-header-row`},G={class:`summary-grid`},K={class:`app-card stat-card`},q={class:`stat-value tabular-nums`},J={class:`app-card stat-card`},Y={class:`stat-value tabular-nums accent`},ae={class:`app-card stat-card`},oe={class:`stat-value tabular-nums primary`},se={class:`filter-chips`,role:`tablist`,"aria-label":`กรองตามสถานะ`},ce=[`onClick`],le={key:0,class:`error-banner`},ue={class:`flex-1`},de={key:2,class:`app-card`},fe={key:3,class:`orders-list`},pe={class:`order-top`},me={class:`order-meta`},he={class:`badge badge-neutral`},ge={class:`order-date`},_e={class:`order-body`},ve={class:`order-info`},ye={class:`order-item`},be={class:`order-store`},xe={class:`order-price-box`},Se={class:`order-total tabular-nums`},Ce={key:0,class:`shipping-sub tabular-nums`},we={key:0,class:`order-extra`},Te=[`onClick`],Ee={key:1,class:`order-note`},De={class:`order-actions`},Oe={class:`icon-actions`},ke={class:`form-row-2`},Ae={class:`form-group`},je={class:`form-group`},Me={class:`form-group`},Ne={class:`form-group`},Pe={class:`form-row-2`},Fe={class:`form-group`},Ie={class:`form-group`},Le={class:`form-row-2`},X={class:`form-group`},Re={class:`form-group`},ze={class:`form-group`},Be={class:`dialog-footer`},Z=_(u({__name:`OnlineOrdersView`,setup(n){let o=ie(),{formatTHB:u,formatDateShortTH:f,formatDateInput:_}=E(),C=w(),T=te(),k=[`Shopee`,`Lazada`,`Grab`,`LINE MAN`,`TikTok Shop`,`อื่นๆ`],N=a(`all`),P=a(!1),F=a(null),I=a(!1),L=a({platform:`Shopee`,store_name:``,item_name:``,price:0,shipping_cost:0,status:`ordered`,date:_(new Date),tracking_number:``,note:``}),R=v(()=>N.value===`all`?o.orders:o.orders.filter(e=>H(e.status)===N.value)),z=v(()=>o.orders.filter(e=>H(e.status)!==`cancelled`).reduce((e,t)=>e+(t.price||0)+(t.shipping_cost||0),0)),V=v(()=>o.orders.filter(e=>{let t=H(e.status);return t===`ordered`||t===`shipping`}).length);function H(e){let t=(e||``).trim();return t===`สั่งซื้อแล้ว`||t===`สั่งแล้ว`?`ordered`:t===`กำลังจัดส่ง`||t===`กำลังส่ง`?`shipping`:t===`ส่งถึงแล้ว`||t===`ได้รับแล้ว`?`delivered`:t===`ยกเลิก`?`cancelled`:t||`ordered`}function Z(e){let t=H(e);return D.find(e=>e.value===t)||{value:t,label:e||`สั่งแล้ว`,color:`neutral`}}function Ve(e){switch(e){case`warn`:return`badge-mango`;case`info`:return`badge-primary`;case`success`:return`badge-success`;case`danger`:return`badge-danger`;default:return`badge-neutral`}}function Q(){F.value=null,L.value={platform:`Shopee`,store_name:``,item_name:``,price:0,shipping_cost:0,status:`ordered`,date:_(new Date),tracking_number:``,note:``},P.value=!0}function He(e){F.value=e,L.value={platform:e.platform||`Shopee`,store_name:e.store_name||``,item_name:e.item_name||``,price:e.price||0,shipping_cost:e.shipping_cost||0,status:H(e.status),date:e.order_date||_(new Date),tracking_number:e.tracking_number||``,note:e.note||``},P.value=!0}async function Ue(){if(!L.value.store_name.trim()||!L.value.item_name.trim()){C.add({severity:`warn`,summary:`กรุณากรอกข้อมูล`,detail:`โปรดระบุชื่อร้านและชื่อสินค้า`,life:3e3});return}I.value=!0;try{F.value?(await o.updateOrder(F.value.id,L.value),C.add({severity:`success`,summary:`สำเร็จ`,detail:`แก้ไขคำสั่งซื้อเรียบร้อยแล้ว`,life:2500})):(await o.addOrder(L.value),C.add({severity:`success`,summary:`สำเร็จ`,detail:`เพิ่มคำสั่งซื้อเรียบร้อยแล้ว`,life:2500})),P.value=!1,await o.fetchOrders()}catch(e){C.add({severity:`error`,summary:`ข้อผิดพลาด`,detail:e?.response?.data?.error?.message||`ไม่สามารถบันทึกคำสั่งซื้อได้`,life:3e3})}finally{I.value=!1}}async function We(e,t){try{await o.updateStatus(e.id,t),await o.fetchOrders(),C.add({severity:`success`,summary:`อัปเดตสถานะแล้ว`,life:2e3})}catch{C.add({severity:`error`,summary:`อัปเดตสถานะไม่สำเร็จ`,life:3e3})}}function Ge(e){T.require({message:`ต้องการลบรายการ "${e.item_name}" ใช่หรือไม่?`,header:`ยืนยันการลบ`,icon:`pi pi-exclamation-triangle`,acceptLabel:`ลบรายการ`,rejectLabel:`ยกเลิก`,acceptClass:`p-button-danger`,accept:async()=>{try{await o.deleteOrder(e.id),C.add({severity:`success`,summary:`ลบสำเร็จ`,life:2e3})}catch{C.add({severity:`error`,summary:`ลบรายการไม่สำเร็จ`,life:3e3})}}})}async function Ke(e){try{await navigator.clipboard.writeText(e),C.add({severity:`info`,summary:`คัดลอกเลขพัสดุแล้ว`,detail:e,life:2e3})}catch{}}async function $(){try{await o.fetchOrders()}catch{}}return b(()=>{$()}),(n,a)=>(c(),s(`div`,U,[g(`div`,W,[a[12]||=l(`<div class="header-left" data-v-bf7136b0><div class="header-icon" data-v-bf7136b0><i class="pi pi-shopping-bag" data-v-bf7136b0></i></div><div data-v-bf7136b0><h1 class="page-title" data-v-bf7136b0>คำสั่งซื้อออนไลน์</h1><p class="page-subtitle" data-v-bf7136b0>ติดตามรายการสั่งอาหาร/ของใช้ออนไลน์และเลขพัสดุ</p></div></div>`,1),y(t(S),{label:`เพิ่มคำสั่งซื้อ`,icon:`pi pi-plus`,onClick:Q})]),g(`div`,G,[g(`div`,K,[a[13]||=g(`span`,{class:`stat-label`},`รายการทั้งหมด`,-1),g(`strong`,q,h(t(o).orders.length)+` รายการ`,1)]),g(`div`,J,[a[14]||=g(`span`,{class:`stat-label`},`รอจัดส่ง / กำลังส่ง`,-1),g(`strong`,Y,h(V.value)+` รายการ`,1)]),g(`div`,ae,[a[15]||=g(`span`,{class:`stat-label`},`ยอดสั่งซื้อรวม`,-1),g(`strong`,oe,h(t(u)(z.value)),1)])]),g(`div`,se,[g(`button`,{type:`button`,class:d([`filter-chip`,{active:N.value===`all`}]),onClick:a[0]||=e=>N.value=`all`},` ทั้งหมด (`+h(t(o).orders.length)+`) `,3),(c(!0),s(r,null,i(t(D),e=>(c(),s(`button`,{key:e.value,type:`button`,class:d([`filter-chip`,{active:N.value===e.value}]),onClick:t=>N.value=e.value},h(e.label),11,ce))),128))]),t(o).error?(c(),s(`div`,le,[a[16]||=g(`i`,{class:`pi pi-exclamation-triangle`},null,-1),g(`span`,ue,h(t(o).error),1),y(t(S),{label:`ลองใหม่`,size:`small`,outlined:``,onClick:$})])):t(o).loading?(c(),ee(M,{key:1,label:`กำลังโหลดรายการคำสั่งซื้อ...`})):R.value.length===0?(c(),s(`div`,de,[y(re,{icon:`pi pi-shopping-bag`,title:`ยังไม่มีรายการคำสั่งซื้อ`,message:`บันทึกรายการสั่งซื้อออนไลน์เพื่อติดตามสถานะและค่าใช้จ่ายได้ง่ายๆ`,actionLabel:`เพิ่มคำสั่งซื้อแรก`,actionIcon:`pi pi-plus`,onAction:Q})])):(c(),s(`div`,fe,[(c(!0),s(r,null,i(R.value,e=>(c(),s(`article`,{key:e.id,class:`app-card order-card`},[g(`div`,pe,[g(`div`,me,[g(`span`,he,h(e.platform),1),g(`span`,ge,h(t(f)(e.order_date)),1)]),g(`span`,{class:d([`badge`,Ve(Z(e.status).color)])},h(Z(e.status).label),3)]),g(`div`,_e,[g(`div`,ve,[g(`h3`,ye,h(e.item_name),1),g(`p`,be,[a[17]||=g(`i`,{class:`pi pi-shop`},null,-1),m(` `+h(e.store_name),1)])]),g(`div`,xe,[g(`strong`,Se,h(t(u)((e.price||0)+(e.shipping_cost||0))),1),e.shipping_cost>0?(c(),s(`span`,Ce,` ค่าส่ง `+h(t(u)(e.shipping_cost)),1)):p(``,!0)])]),e.tracking_number||e.note?(c(),s(`div`,we,[e.tracking_number?(c(),s(`button`,{key:0,type:`button`,class:`tracking-pill`,onClick:t=>Ke(e.tracking_number),title:`แตะเพื่อคัดลอกเลขพัสดุ`},[a[18]||=g(`i`,{class:`pi pi-truck`},null,-1),g(`span`,null,h(e.tracking_number),1),a[19]||=g(`i`,{class:`pi pi-copy`},null,-1)],8,Te)):p(``,!0),e.note?(c(),s(`p`,Ee,h(e.note),1)):p(``,!0)])):p(``,!0),g(`div`,De,[y(t(j),{modelValue:H(e.status),options:t(D),optionLabel:`label`,optionValue:`value`,class:`status-select`,"onUpdate:modelValue":t=>We(e,t)},null,8,[`modelValue`,`options`,`onUpdate:modelValue`]),g(`div`,Oe,[y(t(S),{icon:`pi pi-pencil`,text:``,rounded:``,"aria-label":`แก้ไข`,onClick:t=>He(e)},null,8,[`onClick`]),y(t(S),{icon:`pi pi-trash`,text:``,rounded:``,severity:`danger`,"aria-label":`ลบ`,onClick:t=>Ge(e)},null,8,[`onClick`])])])]))),128))])),y(t(ne),{visible:P.value,"onUpdate:visible":a[11]||=e=>P.value=e,header:F.value?`แก้ไขคำสั่งซื้อ`:`เพิ่มคำสั่งซื้อออนไลน์`,modal:``,style:{width:`92vw`,maxWidth:`500px`}},{default:e(()=>[g(`form`,{class:`order-form`,onSubmit:x(Ue,[`prevent`])},[g(`div`,ke,[g(`div`,Ae,[a[20]||=g(`label`,{class:`form-label`},`แพลตฟอร์ม`,-1),y(t(j),{modelValue:L.value.platform,"onUpdate:modelValue":a[1]||=e=>L.value.platform=e,options:k,fluid:``},null,8,[`modelValue`])]),g(`div`,je,[a[21]||=g(`label`,{class:`form-label`},`วันที่สั่งซื้อ`,-1),y(t(A),{modelValue:L.value.date,"onUpdate:modelValue":a[2]||=e=>L.value.date=e,type:`date`,fluid:``},null,8,[`modelValue`])])]),g(`div`,Me,[a[22]||=g(`label`,{class:`form-label`},`ชื่อร้านค้า *`,-1),y(t(A),{modelValue:L.value.store_name,"onUpdate:modelValue":a[3]||=e=>L.value.store_name=e,placeholder:`เช่น ร้านขนมปังโฮมเมด`,fluid:``},null,8,[`modelValue`])]),g(`div`,Ne,[a[23]||=g(`label`,{class:`form-label`},`รายการสินค้า *`,-1),y(t(A),{modelValue:L.value.item_name,"onUpdate:modelValue":a[4]||=e=>L.value.item_name=e,placeholder:`เช่น แซนด์วิชอกไก่ / กาแฟเย็น`,fluid:``},null,8,[`modelValue`])]),g(`div`,Pe,[g(`div`,Fe,[a[24]||=g(`label`,{class:`form-label`},`ราคาสินค้า (บาท)`,-1),y(t(O),{modelValue:L.value.price,"onUpdate:modelValue":a[5]||=e=>L.value.price=e,min:0,suffix:` บาท`,fluid:``},null,8,[`modelValue`])]),g(`div`,Ie,[a[25]||=g(`label`,{class:`form-label`},`ค่าจัดส่ง (บาท)`,-1),y(t(O),{modelValue:L.value.shipping_cost,"onUpdate:modelValue":a[6]||=e=>L.value.shipping_cost=e,min:0,suffix:` บาท`,fluid:``},null,8,[`modelValue`])])]),g(`div`,Le,[g(`div`,X,[a[26]||=g(`label`,{class:`form-label`},`สถานะ`,-1),y(t(j),{modelValue:L.value.status,"onUpdate:modelValue":a[7]||=e=>L.value.status=e,options:t(D),optionLabel:`label`,optionValue:`value`,fluid:``},null,8,[`modelValue`,`options`])]),g(`div`,Re,[a[27]||=g(`label`,{class:`form-label`},`เลขพัสดุ (ถ้ามี)`,-1),y(t(A),{modelValue:L.value.tracking_number,"onUpdate:modelValue":a[8]||=e=>L.value.tracking_number=e,placeholder:`เช่น TH0123456`,fluid:``},null,8,[`modelValue`])])]),g(`div`,ze,[a[28]||=g(`label`,{class:`form-label`},`หมายเหตุ`,-1),y(t(B),{modelValue:L.value.note,"onUpdate:modelValue":a[9]||=e=>L.value.note=e,rows:`2`,placeholder:`รายละเอียดเพิ่มเติม...`,fluid:``},null,8,[`modelValue`])]),g(`div`,Be,[y(t(S),{type:`button`,label:`ยกเลิก`,severity:`secondary`,outlined:``,onClick:a[10]||=e=>P.value=!1}),y(t(S),{type:`submit`,label:F.value?`บันทึกการแก้ไข`:`เพิ่มคำสั่งซื้อ`,icon:`pi pi-check`,loading:I.value},null,8,[`label`,`loading`])])],32)]),_:1},8,[`visible`,`header`])]))}}),[[`__scopeId`,`data-v-bf7136b0`]]);export{Z as default};