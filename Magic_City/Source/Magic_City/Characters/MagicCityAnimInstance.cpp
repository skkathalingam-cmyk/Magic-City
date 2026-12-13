#include "Characters/MagicCityAnimInstance.h"
#include "Characters/MagicCityCharacterBase.h"
#include "GameFramework/CharacterMovementComponent.h"

void UMagicCityAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	OwningCharacter = Cast<AMagicCityCharacterBase>(TryGetPawnOwner());
	if (OwningCharacter)
	{
		MovementComponent = OwningCharacter->GetCharacterMovement();
	}
}

void UMagicCityAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);

	if (!OwningCharacter)
	{
		OwningCharacter = Cast<AMagicCityCharacterBase>(TryGetPawnOwner());
		if (OwningCharacter)
		{
			MovementComponent = OwningCharacter->GetCharacterMovement();
		}
	}

	if (!OwningCharacter || !MovementComponent)
	{
		return;
	}

	const FVector Velocity = OwningCharacter->GetVelocity();
	GroundSpeed = FVector(Velocity.X, Velocity.Y, 0.0f).Size();
	bIsInAir = MovementComponent->IsFalling();
	bIsSprinting = OwningCharacter->GetIsSprinting();
	bIsCrouching = OwningCharacter->bIsCrouched;
	CrouchWalkPlayRate = (GroundSpeed > 5.0f) ? FMath::Clamp(GroundSpeed / 140.0f, 0.25f, 1.5f) : 1.0f;

	const bool bHasInput = MovementComponent->GetCurrentAcceleration().SizeSquared2D() > 1.0f;
	bShouldMove = (GroundSpeed > 3.0f) && bHasInput;
	bIsMoving = bHasInput || (GroundSpeed > 10.0f);

	// On landing without input, ensure clean immediate Idle recovery
	if (!bIsInAir && !bHasInput && GroundSpeed <= 10.0f)
	{
		bIsMoving = false;
	}

	// Detect movement input start / stop edges for one-shot transition states
	if (bHasInput && !bWasReceivingInput && !bIsInAir)
	{
		StartTimer = StartDuration;
		StopTimer = 0.0f;
	}
	else if (!bHasInput && bWasReceivingInput && GroundSpeed > 10.0f && !bIsInAir)
	{
		StopTimer = StopDuration;
		StartTimer = 0.0f;
	}

	if (StartTimer > 0.0f)
	{
		StartTimer = FMath::Max(0.0f, StartTimer - DeltaSeconds);
	}
	if (StopTimer > 0.0f)
	{
		StopTimer = FMath::Max(0.0f, StopTimer - DeltaSeconds);
	}

	bIsStarting = (StartTimer > 0.0f) && bHasInput;
	bIsStopping = (StopTimer > 0.0f) && !bHasInput;
	bWasReceivingInput = bHasInput;

	// Real-time C++ debugger: log immediately on state edge or every 0.25s
	DebugLogTimer += DeltaSeconds;
	const bool bStateChanged =
		(bIsMoving != bPrevMoving) ||
		(bIsStarting != bPrevStarting) ||
		(bIsStopping != bPrevStopping) ||
		(bIsInAir != bPrevInAir) ||
		(bIsCrouching != bPrevCrouching);

	if (bStateChanged || DebugLogTimer >= 0.25f)
	{
		DebugLogTimer = 0.0f;
		const UEnum* MoveModeEnum = StaticEnum<EMovementMode>();
		const FString ModeStr = MoveModeEnum
			? MoveModeEnum->GetNameStringByValue(static_cast<int64>(MovementComponent->MovementMode))
			: TEXT("Unknown");

		UE_LOG(LogTemp, Display,
			TEXT("[AnimDebug] Speed=%.1f | MaxSpeed=%.1f | VelZ=%.1f | Mode=%s | Input=%d | Moving=%d | Crouching=%d | CrouchRate=%.2f | Stopping=%d (%.2fs) | InAir=%d | Sprint=%d"),
			GroundSpeed,
			MovementComponent->GetMaxSpeed(),
			Velocity.Z,
			*ModeStr,
			bHasInput ? 1 : 0,
			bIsMoving ? 1 : 0,
			bIsCrouching ? 1 : 0,
			CrouchWalkPlayRate,
			bIsStopping ? 1 : 0,
			StopTimer,
			bIsInAir ? 1 : 0,
			bIsSprinting ? 1 : 0);
	}

	bPrevMoving = bIsMoving;
	bPrevStarting = bIsStarting;
	bPrevStopping = bIsStopping;
	bPrevInAir = bIsInAir;
	bPrevCrouching = bIsCrouching;
}
