import{Cn as e,Kn as t,a as n,an as r,bn as i,dn as a,dr as o,gn as s,in as c,ln as l,mr as u,nn as d,pr as f,r as p,t as m,un as h}from"./_plugin-vue_export-helper-D8TN_X3W.js";var g=n.extend({name:`progressspinner`,style:`
.p-progressspinner {
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 100px;
    height: 100px;
}

.p-progressspinner-circle {
    width: 100%;
    height: 100%;
}

.p-progressspinner-circle-track {
    stroke: dt('content.border.color');
}

.p-progressspinner-circle-range {
    stroke: dt('progressspinner.color.one');
    stroke-linecap: round;
    transition: stroke-dashoffset 0.3s;
}

[data-state="determinate"] .p-progressspinner-circle-range {
    transform: rotate(-90deg);
    transform-origin: center;
}

[data-state="indeterminate"] .p-progressspinner-circle {
    animation: p-progressspinner-rotate 2s linear infinite;
    transform-origin: center;
}

[data-state="indeterminate"] .p-progressspinner-circle-range {
    stroke-dasharray: 1, 302;
    stroke-dashoffset: 0;
    animation:
        p-progressspinner-dash 1.5s ease-in-out infinite,
        p-progressspinner-color 6s ease-in-out infinite;
}

.p-progressspinner-value {
    fill: dt('text.muted.color');
}

@keyframes p-progressspinner-rotate {
    100% {
        transform: rotate(360deg);
    }
}

@keyframes p-progressspinner-dash {
    0% {
        stroke-dasharray: 1, 302;
        stroke-dashoffset: 0;
    }
    50% {
        stroke-dasharray: 136, 302;
        stroke-dashoffset: -54px;
    }
    100% {
        stroke-dasharray: 1, 302;
        stroke-dashoffset: -302px;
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
`,classes:{root:`p-progressspinner`,circle:`p-progressspinner-circle`,circleTrack:`p-progressspinner-circle-track`,circleRange:`p-progressspinner-circle-range`,value:`p-progressspinner-value`}}),_={name:`ProgressSpinner`,extends:{name:`BaseProgressSpinner`,extends:p,props:{value:{type:Number,default:null},strokeWidth:{type:Number,default:4},animationDuration:{type:String,default:`2s`},min:{type:Number,default:0},max:{type:Number,default:100}},style:g,provide:function(){return{$pcProgressSpinner:this,$parentInstance:this}}},inheritAttrs:!1,computed:{isDeterminate:function(){return Number.isFinite(this.value)},determinateState:function(){return this.isDeterminate?`determinate`:`indeterminate`},validRange:function(){return Number.isFinite(this.min)&&Number.isFinite(this.max)&&this.max>this.min},clampedValue:function(){if(!this.isDeterminate)return 0;if(!this.validRange)return Number.isFinite(this.min)?this.min:0;var e=Number.isFinite(this.value)?this.value:this.min;return Math.min(Math.max(e,this.min),this.max)},percent:function(){return!this.isDeterminate||!this.validRange?0:(this.clampedValue-this.min)/(this.max-this.min)*100},roundedPercent:function(){return Math.round(this.percent)},radius:function(){return(100-this.strokeWidth)/2},circumference:function(){return 2*Math.PI*this.radius},dashOffset:function(){return this.circumference-this.percent/100*this.circumference},svgStyle:function(){return{"animation-duration":this.animationDuration}}}},v=[`aria-valuemin`,`aria-valuemax`,`aria-valuenow`,`data-state`,`data-value`],y=[`r`,`stroke-width`],b=[`r`,`stroke-width`,`stroke-dasharray`,`stroke-dashoffset`];function x(t,n,a,o,f,p){return i(),r(`div`,s({class:t.cx(`root`),role:`progressbar`,"aria-valuemin":t.min,"aria-valuemax":t.max,"aria-valuenow":p.isDeterminate?p.clampedValue:void 0,"data-state":p.determinateState,"data-value":p.isDeterminate?p.clampedValue:void 0},t.ptmi(`root`)),[(i(),r(`svg`,s({class:t.cx(`circle`),viewBox:`0 0 100 100`,style:p.svgStyle},t.ptm(`circle`)),[d(`circle`,s({class:t.cx(`circleTrack`),cx:`50`,cy:`50`,r:p.radius,fill:`none`,"stroke-width":t.strokeWidth},t.ptm(`circleTrack`)),null,16,y),d(`circle`,s({class:t.cx(`circleRange`),cx:`50`,cy:`50`,r:p.radius,fill:`none`,"stroke-width":t.strokeWidth,"stroke-dasharray":p.isDeterminate?p.circumference:void 0,"stroke-dashoffset":p.isDeterminate?p.dashOffset:void 0},t.ptm(`circleRange`)),null,16,b),p.isDeterminate?(i(),r(`text`,s({key:0,class:t.cx(`value`),x:`50`,y:`50`,"text-anchor":`middle`,"dominant-baseline":`central`},t.ptm(`value`)),[e(t.$slots,`default`,{value:p.clampedValue,percent:p.roundedPercent},function(){return[l(u(p.roundedPercent)+`%`,1)]})],16)):c(``,!0)],16))],16,v)}_.render=x;var S={key:0,class:`loading-label`},C=m(a({__name:`LoadingSpinner`,props:{size:{default:44},label:{},fullscreen:{type:Boolean}},setup(e){return(n,a)=>(i(),r(`div`,{class:o([`loading-container`,{"loading-fullscreen":e.fullscreen}]),role:`status`,"aria-live":`polite`},[h(t(_),{style:f({width:e.size+`px`,height:e.size+`px`}),strokeWidth:4,"aria-label":`กำลังโหลด`},null,8,[`style`]),e.label?(i(),r(`p`,S,u(e.label),1)):c(``,!0)],2))}}),[[`__scopeId`,`data-v-e6d0499e`]]);export{C as t};