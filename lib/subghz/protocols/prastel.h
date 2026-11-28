#pragma once

#include "base.h"

#define SUBGHZ_PROTOCOL_PRASTEL_NAME "Prastel"

/* The 42 bit frame only carries these bits of the serial; the others are not sent
 * and read back as zero */
#define SUBGHZ_PROTOCOL_PRASTEL_SERIAL_MASK (0x001FFFFFUL)

typedef struct SubGhzProtocolDecoderPrastel SubGhzProtocolDecoderPrastel;

extern const SubGhzProtocolDecoder subghz_protocol_prastel_decoder;
extern const SubGhzProtocolEncoder subghz_protocol_prastel_encoder;
extern const SubGhzProtocol subghz_protocol_prastel;

/**
 * Allocate SubGhzProtocolDecoderPrastel.
 * @param environment Pointer to a SubGhzEnvironment instance
 * @return SubGhzProtocolDecoderPrastel* pointer to a SubGhzProtocolDecoderPrastel instance
 */
void* subghz_protocol_decoder_prastel_alloc(SubGhzEnvironment* environment);

/**
 * Parse a raw sequence of levels and durations received from the air.
 * @param context Pointer to a SubGhzProtocolDecoderPrastel instance
 * @param level Signal level true-high false-low
 * @param duration Duration of this level in, us
 */
void subghz_protocol_decoder_prastel_feed(void* context, bool level, uint32_t duration);

/**
 * Deserialize data SubGhzProtocolDecoderPrastel.
 * @param context Pointer to a SubGhzProtocolDecoderPrastel instance
 * @param flipper_format Pointer to a FlipperFormat instance
 * @return status
 */
SubGhzProtocolStatus
    subghz_protocol_decoder_prastel_deserialize(void* context, FlipperFormat* flipper_format);

/**
 * Getting a textual representation of the received data.
 * @param context Pointer to a SubGhzProtocolDecoderPrastel instance
 * @param output Resulting text
 */
void subghz_protocol_decoder_prastel_get_string(void* context, FuriString* output);
