Shader "StarsPlanetsAndMoons/StarField"
{
    Properties
    {
        _StarMap ("Star map (sRGB, equirectangular)", 2D) = "black" {}
        _Brightness ("Brightness", Range(0, 4)) = 1.4
        _ShellRadius ("Shell radius", Float) = 500
    }
    SubShader
    {
        Tags { "RenderType" = "Background" "RenderPipeline" = "UniversalPipeline" "Queue" = "Background" "PreviewType" = "Skybox" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            ZWrite Off
            ZTest Always
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_StarMap); SAMPLER(sampler_StarMap);

            CBUFFER_START(UnityPerMaterial)
                half _Brightness;
                float _ShellRadius;
            CBUFFER_END

            half4 _StorybookUpperSky;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                float3 positionWS = _WorldSpaceCameraPos + normalize(input.positionOS.xyz) * _ShellRadius;
                output.positionCS = TransformWorldToHClip(positionWS);
                output.uv = input.uv;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                half3 stars = SAMPLE_TEXTURE2D(_StarMap, sampler_StarMap, input.uv).rgb;
                return half4(lerp(stars * _Brightness, _StorybookUpperSky.rgb, _StorybookUpperSky.a), 1);
            }
            ENDHLSL
        }
    }
}
