import{At as e,Bt as t,C as n,Lt as r,Mt as i,Nt as a,Rt as o,S as s,Wt as c,an as l,cn as u,ln as d,o as f,on as p}from"./index-DxUyOjOI.js";var m=n.extend({name:`progressspinner`,style:`
    .p-progressspinner {
        position: relative;
        margin: 0 auto;
        width: 100px;
        height: 100px;
        display: inline-block;
    }

    .p-progressspinner::before {
        content: '';
        display: block;
        padding-top: 100%;
    }

    .p-progressspinner-spin {
        height: 100%;
        transform-origin: center center;
        width: 100%;
        position: absolute;
        top: 0;
        bottom: 0;
        left: 0;
        right: 0;
        margin: auto;
        animation: p-progressspinner-rotate 2s linear infinite;
    }

    .p-progressspinner-circle {
        stroke-dasharray: 89, 200;
        stroke-dashoffset: 0;
        stroke: dt('progressspinner.colorOne');
        animation:
            p-progressspinner-dash 1.5s ease-in-out infinite,
            p-progressspinner-color 6s ease-in-out infinite;
        stroke-linecap: round;
    }

    @keyframes p-progressspinner-rotate {
        100% {
            transform: rotate(360deg);
        }
    }
    @keyframes p-progressspinner-dash {
        0% {
            stroke-dasharray: 1, 200;
            stroke-dashoffset: 0;
        }
        50% {
            stroke-dasharray: 89, 200;
            stroke-dashoffset: -35px;
        }
        100% {
            stroke-dasharray: 89, 200;
            stroke-dashoffset: -124px;
        }
    }
    @keyframes p-progressspinner-color {
        100%,
        0% {
            stroke: dt('progressspinner.color.one');
        }
        40% {
            stroke: dt('progressspinner.color.two');
        }
        66% {
            stroke: dt('progressspinner.color.three');
        }
        80%,
        90% {
            stroke: dt('progressspinner.color.four');
        }
    }
`,classes:{root:`p-progressspinner`,spin:`p-progressspinner-spin`,circle:`p-progressspinner-circle`}}),h={name:`ProgressSpinner`,extends:{name:`BaseProgressSpinner`,extends:s,props:{strokeWidth:{type:String,default:`2`},fill:{type:String,default:`none`},animationDuration:{type:String,default:`2s`}},style:m,provide:function(){return{$pcProgressSpinner:this,$parentInstance:this}}},inheritAttrs:!1,computed:{svgStyle:function(){return{"animation-duration":this.animationDuration}}}},g=[`fill`,`stroke-width`];h.render=function(n,r,i,o,s,l){return c(),a(`div`,t({class:n.cx(`root`),role:`progressbar`},n.ptmi(`root`)),[(c(),a(`svg`,t({class:n.cx(`spin`),viewBox:`25 25 50 50`,style:l.svgStyle},n.ptm(`spin`)),[e(`circle`,t({class:n.cx(`circle`),cx:`50`,cy:`50`,r:`20`,fill:n.fill,"stroke-width":n.strokeWidth,strokeMiterlimit:`10`},n.ptm(`circle`)),null,16,g)],16))],16)};var _={key:0,class:`loading-label`},v=f(o({__name:`LoadingSpinner`,props:{size:{default:44},label:{},fullscreen:{type:Boolean}},setup(e){return(t,n)=>(c(),a(`div`,{class:p([`loading-container`,{"loading-fullscreen":e.fullscreen}]),role:`status`,"aria-live":`polite`},[r(l(h),{style:u({width:e.size+`px`,height:e.size+`px`}),strokeWidth:`4`,"aria-label":`กำลังโหลด`},null,8,[`style`]),e.label?(c(),a(`p`,_,d(e.label),1)):i(``,!0)],2))}}),[[`__scopeId`,`data-v-a202fe17`]]);export{v as t};