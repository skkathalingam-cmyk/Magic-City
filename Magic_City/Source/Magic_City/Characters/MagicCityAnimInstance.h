#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "MagicCityAnimInstance.generated.h"

class AMagicCityCharacterBase;
class UCharacterMovementComponent;

UCLASS()
class MAGIC_CITY_API UMagicCityAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

protected:
	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	TObjectPtr<AMagicCityCharacterBase> OwningCharacter;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	TObjectPtr<UCharacterMovementComponent> MovementComponent;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	float GroundSpeed = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	bool bShouldMove = false;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	bool bIsMoving = false;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	bool bIsStarting = false;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	bool bIsStopping = false;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	bool bIsInAir = false;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	bool bIsSprinting = false;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	bool bIsCrouching = false;

	UPROPERTY(BlueprintReadOnly, Category = "MagicCity|Animation")
	float CrouchWalkPlayRate = 1.0f;

private:
	static constexpr float StartDuration = 0.0f;
	static constexpr float StopDuration = 0.7f;

	bool bWasReceivingInput = false;
	bool bPrevMoving = false;
	bool bPrevStarting = false;
	bool bPrevStopping = false;
	bool bPrevInAir = false;
	bool bPrevCrouching = false;
	float StartTimer = 0.0f;
	float StopTimer = 0.0f;
	float DebugLogTimer = 0.0f;
};
