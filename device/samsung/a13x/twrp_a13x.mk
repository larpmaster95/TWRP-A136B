$(call inherit-product-if-exists, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)
$(call inherit-product, vendor/twrp/config/common.mk)
PRODUCT_NAME := twrp_a13x
PRODUCT_DEVICE := a13x
PRODUCT_BRAND := samsung
PRODUCT_MODEL := SM-A136B
PRODUCT_MANUFACTURER := samsung
PRODUCT_USE_DYNAMIC_PARTITIONS := true
