Shader "StarsPlanetsAndMoons/EarthSurface"
{
    Properties
    {
        _DayMap ("Day map (sRGB)", 2D) = "white" {}
        _OceanMask ("Ocean mask (white = sea)", 2D) = "black" {}
        _NightLights ("Night lights (sRGB)", 2D) = "black" {}
        _DayExposure ("Day exposure", Range(0.2, 2)) = 0.85
        _Saturation ("Land saturation", Range(0, 2)) = 1.05
        _OceanBrightness ("Ocean brightness", Range(0.5, 4)) = 2.2
        _OceanTint ("Ocean tint", Color) = (0.75, 0.95, 1.2, 1)
        _TerminatorSoftness ("Terminator softness", Range(0.01, 0.4)) = 0.1
        _TwilightWidth ("Twilight width", Range(0.05, 0.6)) = 0.22
        _TwilightColor ("Twilight tint", Color) = (1, 0.62, 0.42, 1)
        _NightAmbient ("Dark side visibility", Range(0, 0.2)) = 0.045
        _NightTint ("Dark side tint", Color) = (0.32, 0.45, 0.85, 1)
        _LightsIntensity ("City lights", Range(0, 8)) = 2.5
        _SpecularStrength ("Ocean glint", Range(0, 2)) = 0.55
        _Shininess ("Glint tightness", Range(4, 400)) = 90
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            ZWrite On
            Cull Back

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_DayMap); SAMPLER(sampler_DayMap);
            TEXTURE2D(_OceanMask); SAMPLER(sampler_OceanMask);
            TEXTURE2D(_NightLights); SAMPLER(sampler_NightLights);

            CBUFFER_START(UnityPerMaterial)
                half _DayExposure;
                half _Saturation;
                half _OceanBrightness;
                half4 _OceanTint;
                half _TerminatorSoftness;
                half _TwilightWidth;
                half4 _TwilightColor;
                half _NightAmbient;
                half4 _NightTint;
                half _LightsIntensity;
                half _SpecularStrength;
                half _Shininess;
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
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.uv = input.uv;
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                half3 normal = normalize(input.normalWS);
                half3 viewDirection = GetWorldSpaceNormalizeViewDir(input.positionWS);
                Light sun = GetMainLight();
                half sunDot = dot(normal, sun.direction);

                half3 day = SAMPLE_TEXTURE2D(_DayMap, sampler_DayMap, input.uv).rgb;
                half oceanMask = SAMPLE_TEXTURE2D(_OceanMask, sampler_OceanMask, input.uv).r;
                half luma = dot(day, half3(0.2126, 0.7152, 0.0722));
                day = lerp(luma.xxx, day, _Saturation);
                day = lerp(day, day * _OceanBrightness * _OceanTint.rgb, oceanMask);

                half lit = smoothstep(-_TerminatorSoftness, _TerminatorSoftness, sunDot);
                half shape = 0.25 + 0.75 * pow(saturate(sunDot), 0.6);
                half twilight = exp(-pow(sunDot / _TwilightWidth, 2));
                half3 sunColor = sun.color * lerp(half3(1, 1, 1), _TwilightColor.rgb, twilight);

                half3 color = day * sunColor * lit * shape * _DayExposure;
                color += day * _NightTint.rgb * _NightAmbient * (1 - lit);

                half darkness = 1 - smoothstep(-0.02, 0.2, sunDot);
                half3 lights = SAMPLE_TEXTURE2D(_NightLights, sampler_NightLights, input.uv).rgb;
                color += lights * _LightsIntensity * darkness;

                half3 halfVector = normalize(sun.direction + viewDirection);
                half glint = pow(saturate(dot(normal, halfVector)), _Shininess) * oceanMask * _SpecularStrength;
                color += sunColor * glint * lit;

                return half4(color, 1);
            }
            ENDHLSL
        }
    }
}
