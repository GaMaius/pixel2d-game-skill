// 맞은 순간 인물을 하얗게(또는 _FlashColor 로) 덮는 스프라이트 셰이더. FighterView 가 _Flash(0~1)를 정한다.
// Sprites/Default 와 같은 섞기(미리 곱한 알파)라, _Flash = 0 이면 Sprites/Default 와 똑같이 그린다.
// Resources 아래에 두어 빌드에 늘 들어간다(Resources.Load<Shader>("Shaders/SpriteFlash")).
Shader "Arcana/SpriteFlash"
{
    Properties
    {
        [PerRendererData] _MainTex ("Sprite Texture", 2D) = "white" {}
        _Flash ("Flash", Range(0, 1)) = 0
        _FlashColor ("Flash Color", Color) = (1, 1, 1, 1)
        // 법선 그림으로 명암이 빛을 따른다(2026-12-03, docs/11 7절). _Shade = 0 이면 전과 똑같이 그린다.
        _NormalTex ("Normal Map", 2D) = "bump" {}
        _LightDir ("Light Direction", Vector) = (-0.5, 0.5, 0.7, 0)
        _Shade ("Shade Strength", Range(0, 1)) = 0
        // 등진 면이 어두워지는 바닥(밝기가 이만큼 넘게 줄지 않는다). 없으면 옆을 보는 가장자리가 새까맣게 된다(2026-12-03 검토).
        _ShadeFloor ("Shade Floor", Range(0, 1)) = 0.45
        _LightColor ("Light Color", Color) = (1, 1, 1, 1)
        // 둘째 빛(밝히기만 한다)과 반사광(가장 센 빛이 땅에서 되비친 빛 — 등진 아래쪽 면을 되살린다).
        _Light2Dir ("Light 2 Direction", Vector) = (0.5, 0.5, 0.7, 0)
        _Light2Color ("Light 2 Color", Color) = (1, 1, 1, 1)
        _Shade2 ("Light 2 Strength", Range(0, 1)) = 0
        _Bounce ("Bounce Strength", Range(0, 1)) = 0
        _BounceColor ("Bounce Color", Color) = (1, 1, 1, 1)
    }

    SubShader
    {
        Tags { "Queue" = "Transparent" "IgnoreProjector" = "True" "RenderType" = "Transparent" "PreviewType" = "Plane" "CanUseSpriteAtlas" = "True" }
        Cull Off
        Lighting Off
        ZWrite Off
        Blend One OneMinusSrcAlpha

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            fixed _Flash;
            fixed4 _FlashColor;
            sampler2D _NormalTex;
            float4 _LightDir;
            fixed _Shade;
            fixed _ShadeFloor;
            fixed4 _LightColor;
            float4 _Light2Dir;
            fixed4 _Light2Color;
            fixed _Shade2;
            fixed _Bounce;
            fixed4 _BounceColor;

            // 도트의 단이 무너지지 않게 다섯 단으로 끊는다.
            float steps(float t) { return floor(t * 5.0 + 0.5) / 5.0; }

            struct appdata
            {
                float4 vertex : POSITION;
                float4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            struct v2f
            {
                float4 pos : SV_POSITION;
                fixed4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                fixed4 c = tex2D(_MainTex, i.uv) * i.color;
                // 빛이 오는 쪽을 보는 면은 밝게, 등진 면은 어둡게. 평평한 면(법선이 화면을 봄)은 그대로다.
                // 도트의 단이 무너지지 않게 다섯 단으로 끊는다.
                float3 n = normalize(tex2D(_NormalTex, i.uv).xyz * 2.0 - 1.0);
                float3 l = normalize(_LightDir.xyz);
                // dot(n,l) - l.z 는 -1-l.z .. 1-l.z: 어둡히는 쪽이 밝히는 쪽보다 훨씬 깊다. 어둡히는 쪽만 -1..0 으로 맞춘다.
                float d = dot(n, l) - l.z;
                float t = steps((d >= 0.0 ? d : d / (1.0 + l.z)) * _Shade * 1.6);
                float3 l2 = normalize(_Light2Dir.xyz);
                float t2 = steps(max(0.0, dot(n, l2) - l2.z) * _Shade2 * 1.6);
                // 반사광은 가장 센 빛의 맞은편 아래에서 온다(땅에서 튀어 오른 빛).
                float3 lb = normalize(float3(-l.x * 0.6, -0.8, 0.45));
                float tb = steps(max(0.0, dot(n, lb) - lb.z) * _Bounce * 1.6);
                float dark = max(min(t, 0.0), -_ShadeFloor);
                float3 gain = 1.0 + max(t, 0.0) * _LightColor.rgb + dark + t2 * _Light2Color.rgb + tb * _BounceColor.rgb;
                c.rgb = saturate(c.rgb * gain);
                c.rgb = lerp(c.rgb, _FlashColor.rgb, _Flash);
                c.rgb *= c.a;
                return c;
            }
            ENDCG
        }
    }
}
