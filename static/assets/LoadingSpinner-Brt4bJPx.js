import{Bt as e,Ht as t,Jt as n,N as r,P as i,Ut as a,Xt as o,en as s,gn as c,hn as l,o as u,qt as d,vn as f,yn as p}from"./index-j_a_Im2d.js";var m=i.extend({name:`progressspinner`,style:`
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
`,classes:{root:`p-progressspinner`,spin:`p-progressspinner-spin`,circle:`p-progressspinner-circle`}}),h={name:`ProgressSpinner`,extends:{name:`BaseProgressSpinner`,extends:r,props:{strokeWidth:{type:String,default:`2`},fill:{type:String,default:`none`},animationDuration:{type:String,default:`2s`}},style:m,provide:function(){return{$pcProgressSpinner:this,$parentInstance:this}}},inheritAttrs:!1,computed:{svgStyle:function(){return{"animation-duration":this.animationDuration}}}},g=[`fill`,`stroke-width`];h.render=function(t,n,r,i,c,l){return s(),a(`div`,o({class:t.cx(`root`),role:`progressbar`},t.ptmi(`root`)),[(s(),a(`svg`,o({class:t.cx(`spin`),viewBox:`25 25 50 50`,style:l.svgStyle},t.ptm(`spin`)),[e(`circle`,o({class:t.cx(`circle`),cx:`50`,cy:`50`,r:`20`,fill:t.fill,"stroke-width":t.strokeWidth,strokeMiterlimit:`10`},t.ptm(`circle`)),null,16,g)],16))],16)};var _={key:0,class:`loading-label`},v=u(n({__name:`LoadingSpinner`,props:{size:{default:44},label:{},fullscreen:{type:Boolean}},setup(n){return(r,i)=>(s(),a(`div`,{class:c([`loading-container`,{"loading-fullscreen":n.fullscreen}]),role:`status`,"aria-live":`polite`},[e(`div`,{class:`spinner-ring`,style:f({width:n.size+`px`,height:n.size+`px`})},[d(l(h),{style:f({width:n.size+`px`,height:n.size+`px`}),strokeWidth:`3.5`,animationDuration:`1.4s`,fill:`transparent`,"aria-label":`กำลังโหลด`},null,8,[`style`])],4),n.label?(s(),a(`p`,_,p(n.label),1)):t(``,!0)],2))}}),[[`__scopeId`,`data-v-20cdd549`]]);export{v as t};