Shader "StarsPlanetsAndMoons/EarthClouds"
{
    Properties
    {
        _CloudMap ("Cloud coverage (linear, R)", 2D) = "black" {}
        _Opacity ("Opacity", Range(0, 1)) = 0.9
        _CoverageLow ("Coverage threshold", Range(0, 0.9)) = 0.25
        _CoverageHigh ("Full coverage at", Range(0.1, 1)) = 0.85
        _DayExposure ("Day exposure", Range(0.2, 2)) = 0.95
        _TerminatorSoftness ("Terminator softness", Range(0.01, 0.4)) = 0.12
        _TwilightWidth ("Twilight width", Range(0.05, 0.6)) = 0.22
        _TwilightColor ("Twilight tint", Color) = (1, 0.6, 0.4, 1)
        _NightAmbient ("Dark side visibility", Range(0, 0.2)) = 0.025
        _NightTint ("Dark side tint", Color) = (0.32, 0.45, 0.85, 1)
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Back

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_CloudMap); SAMPLER(sampler_CloudMap);

            CBUFFER_START(UnityPerMaterial)
                half _Opacity;
                half _CoverageLow;
                half _CoverageHigh;
                half _DayExposure;
                half _TerminatorSoftness;
                half _TwilightWidth;
                half4 _TwilightColor;
                half _NightAmbient;
                half4 _NightTint;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
                float2 uv : TEXCOORD1;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.uv = input.uv;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                half3 normal = normalize(input.normalWS);
                Light sun = GetMainLight();
                half sunDot = dot(normal, sun.direction);

                half coverage = SAMPLE_TEXTURE2D(_CloudMap, sampler_CloudMap, input.uv).r;
                half alpha = smoothstep(_CoverageLow, _CoverageHigh, coverage) * _Opacity;

                half lit = smoothstep(-_TerminatorSoftness, _TerminatorSoftness, sunDot);
                half shape = 0.3 + 0.7 * pow(saturate(sunDot), 0.5);
                half twilight = exp(-pow(sunDot / _TwilightWidth, 2));
                half3 sunColor = sun.color * lerp(half3(1, 1, 1), _TwilightColor.rgb, twilight);

                half3 color = sunColor * lit * shape * _DayExposure + _NightTint.rgb * _NightAmbient * (1 - lit);
                return half4(color * alpha, alpha);
            }
            ENDHLSL
        }
    }
}
