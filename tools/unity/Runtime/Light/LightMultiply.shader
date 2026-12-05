// 빛 지도를 화면에 곱한다(LightField). 빛 지도가 흰색이면 그대로, 어두우면 그만큼 어두워진다.
// Resources 아래에 두어 빌드에 늘 들어간다(Resources.Load<Shader>("Shaders/LightMultiply")).
Shader "Arcana/LightMultiply"
{
    Properties
    {
        _MainTex ("Light Map", 2D) = "white" {}
    }

    SubShader
    {
        Tags { "Queue" = "Transparent" "IgnoreProjector" = "True" "RenderType" = "Transparent" }
        Cull Off
        Lighting Off
        ZWrite Off
        ZTest Always
        Blend DstColor Zero

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MainTex;

            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                fixed4 c = tex2D(_MainTex, i.uv);
                return fixed4(c.rgb, 1);
            }
            ENDCG
        }
    }
}
