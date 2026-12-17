Shader "StarsPlanetsAndMoons/CloudDeck"
{
    Properties
    {
        _CloudMap ("Cloud noise (A = density)", 2D) = "black" {}
        _TileMetres ("Metres per tile", Float) = 2400
        _Coverage ("Coverage", Range(0, 1)) = 0.62
        _Softness ("Edge softness", Range(0.01, 0.5)) = 0.12
        _Opacity ("Opacity", Range(0, 1)) = 0.95
        _LitColor ("Sunlit colour", Color) = (1, 0.98, 0.95, 1)
        _ShadeColor ("Shaded colour", Color) = (0.6, 0.66, 0.8, 1)
        _AmbientBoost ("Ambient boost", Range(0, 3)) = 1.2
        _TwilightColor ("Twilight glow", Color) = (0.95, 0.55, 0.5, 1)
        _FadeAbove ("Fade-in height above layer (m)", Float) = 150
        _Radius ("Deck radius around the camera (m)", Float) = 4500
        _Drift ("Drift (m/s, xz)", Vector) = (4, 0, 2, 0)
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_CloudMap); SAMPLER(sampler_CloudMap);

            CBUFFER_START(UnityPerMaterial)
                float _TileMetres;
                half _Coverage;
                half _Softness;
                half _Opacity;
                half4 _LitColor;
                half4 _ShadeColor;
                half _AmbientBoost;
                half4 _TwilightColor;
                float _FadeAbove;
                float _Radius;
                float4 _Drift;
            CBUFFER_END

            float _StorybookDaylight;
            float _StorybookTwilight;

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half fogFactor : TEXCOORD1;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.fogFactor = ComputeFogFactor(output.positionCS.z);
                return output;
            }

            half Density(float2 uv)
            {
                half broad = SAMPLE_TEXTURE2D(_CloudMap, sampler_CloudMap, uv).a;
                half detail = SAMPLE_TEXTURE2D(_CloudMap, sampler_CloudMap, uv * 3.7 + 0.31).a;
                half fine = SAMPLE_TEXTURE2D(_CloudMap, sampler_CloudMap, uv * 11.3 + 0.67).a;
                return broad * 0.7 + detail * 0.2 + fine * 0.1;
            }

            half4 frag(Varyings input) : SV_Target
            {
                float height = input.positionWS.y;
                float2 layerOffset = float2(frac(height * 0.01371), frac(height * 0.02913)) * 7.0;
                float2 uv = (input.positionWS.xz + _Drift.xz * _Time.y) / _TileMetres + layerOffset;

                half density = Density(uv);
                half threshold = 1 - _Coverage;
                half cover = smoothstep(threshold - _Softness, threshold + _Softness, density);

                Light sun = GetMainLight();
                float2 towardsSun = normalize(sun.direction.xz + 1e-4) * 0.015;
                half densityTowardsSun = SAMPLE_TEXTURE2D(_CloudMap, sampler_CloudMap, uv + towardsSun).a;
                half exposure = saturate(0.55 + (density - densityTowardsSun) * 4);
                half sunHeight = saturate(sun.direction.y * 2.5 + 0.2);
                half3 ambient = SampleSH(half3(0, 1, 0)) * _AmbientBoost;
                half twilightGlow = _StorybookTwilight * saturate(_StorybookDaylight * 4);
                half3 light = sun.color * sunHeight * lerp(0.6, 1.0, exposure) + ambient + _TwilightColor.rgb * twilightGlow * exposure;
                half3 colour = lerp(_ShadeColor.rgb, _LitColor.rgb, exposure) * light;

                float above = saturate((_WorldSpaceCameraPos.y - height) / _FadeAbove);
                float reach = 1 - smoothstep(_Radius * 0.55, _Radius, length(input.positionWS.xz - _WorldSpaceCameraPos.xz));
                half alpha = cover * _Opacity * above * reach;

                colour = MixFog(colour, input.fogFactor);
                return half4(colour * alpha, alpha);
            }
            ENDHLSL
        }
    }
}
