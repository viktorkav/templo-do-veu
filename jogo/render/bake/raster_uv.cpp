// Rasterize a GLB lightmap chart into a small tile of world points and normals.
#include <algorithm>
#include <cmath>
#include <cstdint>

extern "C" void raster_uv(int side, int count, const int32_t* indices,
                          const float* uv, const float* positions, const float* normals, float* tile) {
    const int inside = side - 4;
    for (int k = 0; k < count; k += 3) {
        int a=indices[k], b=indices[k+1], c=indices[k+2];
        float x0=uv[2*a]*inside+2, y0=uv[2*a+1]*inside+2;
        float bx=uv[2*b]*inside+2-x0, by=uv[2*b+1]*inside+2-y0;
        float cx=uv[2*c]*inside+2-x0, cy=uv[2*c+1]*inside+2-y0;
        float det=bx*cy-by*cx;
        if (std::abs(det)<1.e-8f) continue;
        int x1=std::max(2,int(std::floor(x0+std::min({0.f,bx,cx}))));
        int x2=std::min(side-3,int(std::ceil(x0+std::max({0.f,bx,cx}))));
        int y1=std::max(2,int(std::floor(y0+std::min({0.f,by,cy}))));
        int y2=std::min(side-3,int(std::ceil(y0+std::max({0.f,by,cy}))));
        for (int y=y1; y<=y2; ++y) for (int x=x1; x<=x2; ++x) {
            float u=((x+.5f-x0)*cy-(y+.5f-y0)*cx)/det;
            float v=(bx*(y+.5f-y0)-by*(x+.5f-x0))/det;
            if (u<0 || v<0 || u+v>1) continue;
            float* p=tile+(y*side+x)*6;
            for(int j=0;j<3;j++){
                p[j]=positions[a*3+j]*(1-u-v)+positions[b*3+j]*u+positions[c*3+j]*v;
                p[j+3]=normals[a*3+j]*(1-u-v)+normals[b*3+j]*u+normals[c*3+j]*v;
            }
        }
    }
}
