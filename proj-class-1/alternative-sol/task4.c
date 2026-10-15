#include <stdio.h>
#include <stdlib.h>
#include <math.h>

#define VERTICES 5
#define M_PI 3.14159265358979323846


typedef struct {
    int prec;
    int next;
    int weight;
} arc;

typedef struct {
    int x;
    int y;
} pos;


FILE *image;


int main() {

    pos positions[VERTICES];

    for (int i = 0; i < VERTICES; i++) {
        // Equally spaced vertices on a circle: angle_i = i * 360 / VERTICES.
        // For sin/cos, convert to radians: angle * pi / 180.
        double angle = i * 360.0 / VERTICES;
        positions[i].x = (int)lround(300 + 200 * cos(angle * M_PI / 180));
        positions[i].y = (int)lround(150 + 100 * sin(angle * M_PI / 180));
    }


    arc arcs[VERTICES] = {
        {0, 1, 5},
        {1, 2, 10},
        {2, 3, 15},
        {3, 4, 20},
        {4, 0, 25}
    };


    image = fopen("output.svg", "w");

    if (image == NULL) {
        printf("Error opening file.\n");
        return 1;
    }

    fprintf(image, "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"600\" height=\"300\" viewBox=\"0 0 600 300\">\n");
    fprintf(image, "<rect width=\"600\" height=\"300\" fill=\"white\" />\n");


    for (int i = 0; i < VERTICES; i++) {
        fprintf(image, "<line x1=\"%d\" y1=\"%d\" x2=\"%d\" y2=\"%d\" stroke=\"black\" stroke-width=\"2\" />\n",
                positions[arcs[i].prec].x, positions[arcs[i].prec].y,
                positions[arcs[i].next].x, positions[arcs[i].next].y);
    }

    for (int i = 0; i < VERTICES; i++) {
        // Il punto medio di un arco e' la media delle coordinate degli estremi.
        double mid_x = (positions[arcs[i].prec].x + positions[arcs[i].next].x) / 2.0;
        double mid_y = (positions[arcs[i].prec].y + positions[arcs[i].next].y) / 2.0;
        fprintf(image, "<text x=\"%.1f\" y=\"%.1f\" text-anchor=\"middle\" dominant-baseline=\"central\" font-size=\"16\" fill=\"black\" stroke=\"white\" stroke-width=\"5\" stroke-linejoin=\"round\" paint-order=\"stroke\">%d</text>\n",
                mid_x, mid_y, arcs[i].weight);
    }

    for (int i = 0; i < VERTICES; i++) {
        fprintf(image, "<circle cx=\"%d\" cy=\"%d\" r=\"20\" fill=\"lightblue\" stroke=\"black\" stroke-width=\"2\" />\n",
                positions[i].x, positions[i].y);
        fprintf(image, "<text x=\"%d\" y=\"%d\" text-anchor=\"middle\" alignment-baseline=\"central\" font-size=\"12\">%d</text>\n",
                positions[i].x, positions[i].y, i);
    }


    fprintf(image, "</svg>\n");
    fclose(image);

    return 0;
}


